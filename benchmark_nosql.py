import csv
import hashlib
import os
import time
import psutil
from pymongo import ASCENDING, MongoClient
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

# 1. Connect to real local MongoDB
client = MongoClient("mongodb://localhost:27017/")
db = client["seg2102_research"]

# 2. AES-256-GCM (256-bit key = 32 bytes)
aes_key = AESGCM.generate_key(bit_length=256)
aesgcm = AESGCM(aes_key)


def encrypt_aes256(plaintext: str) -> str:
    nonce = os.urandom(12)
    ct = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
    return (nonce + ct).hex()


def decrypt_aes256(hex_blob: str) -> str:
    raw = bytes.fromhex(hex_blob)
    nonce, ct = raw[:12], raw[12:]
    return aesgcm.decrypt(nonce, ct, None).decode("utf-8")


def generate_record(i: int, mode: str) -> dict:
    ssn = f"990101-10-{i:04d}"
    diagnosis = f"Condition_Type_{i % 25}"

    record = {
        "record_id": i,
        "department": f"Dept_{i % 10}",
        "timestamp": time.time(),
        "ssn": ssn,
        "diagnosis": diagnosis,
    }

    if mode == "rbac_tls":
        raw_str = f"{i}|{ssn}|{diagnosis}".encode("utf-8")
        record["integrity_hash"] = hashlib.sha256(raw_str).hexdigest()
        record["access_role"] = "clinician_read_write"

    elif mode == "field_encrypted":
        record["ssn"] = encrypt_aes256(ssn)
        record["diagnosis"] = encrypt_aes256(diagnosis)
        raw_str = f"{i}|{record['ssn']}|{record['diagnosis']}".encode("utf-8")
        record["integrity_hash"] = hashlib.sha256(raw_str).hexdigest()
        record["access_role"] = "encrypted_vault_only"

    return record


def run_benchmark(scales=(10000, 50000, 100000), num_queries=1000, warmup=20):
    modes = ["baseline", "rbac_tls", "field_encrypted"]
    rows = []
    proc = psutil.Process(os.getpid())

    for n in scales:
        print(f"\n=== Dataset Scale: N = {n:,} records ===")
        for mode in modes:
            col_name = f"records_{mode}_{n}"
            db.drop_collection(col_name)
            col = db[col_name]

            col.create_index([("record_id", ASCENDING)])
            col.create_index([("ssn", ASCENDING)])

            # Write throughput (includes encryption/hashing overhead)
            proc.cpu_percent(interval=None)
            t_start = time.perf_counter()
            batch = [generate_record(i, mode) for i in range(n)]
            col.insert_many(batch, ordered=False)
            write_elapsed = time.perf_counter() - t_start
            write_cpu = proc.cpu_percent(interval=None)
            write_ops = n / write_elapsed

            # Warm-up queries
            for w in range(warmup):
                _ = col.find_one({"record_id": (w * 37) % n})

            # Point-query read latency
            latencies = []
            for q in range(num_queries):
                target_id = (q * 97) % n
                t0 = time.perf_counter()
                doc = col.find_one({"record_id": target_id})
                if mode == "field_encrypted" and doc:
                    _ = decrypt_aes256(doc["ssn"])
                    _ = decrypt_aes256(doc["diagnosis"])
                latencies.append((time.perf_counter() - t0) * 1000.0)

            latencies.sort()
            avg_lat = sum(latencies) / len(latencies)
            p95_lat = latencies[int(0.95 * len(latencies)) - 1]

            # Real WiredTiger storage size
            stats = db.command("collStats", col_name)
            data_mb = stats.get("size", 0) / (1024 * 1024)
            index_mb = stats.get("totalIndexSize", 0) / (1024 * 1024)
            total_mb = data_mb + index_mb

            row = {
                "dataset_size": n,
                "mode": mode,
                "write_ops_per_sec": round(write_ops, 2),
                "avg_read_latency_ms": round(avg_lat, 4),
                "p95_read_latency_ms": round(p95_lat, 4),
                "cpu_percent": round(write_cpu, 1),
                "data_size_mb": round(data_mb, 2),
                "index_size_mb": round(index_mb, 2),
                "total_storage_mb": round(total_mb, 2),
            }
            rows.append(row)
            print(
                f"  [{mode.upper():15s}] Write: {row['write_ops_per_sec']:10,.1f} ops/s | "
                f"Avg Read: {row['avg_read_latency_ms']:.4f} ms | "
                f"P95: {row['p95_read_latency_ms']:.4f} ms | "
                f"CPU: {row['cpu_percent']:5.1f}% | "
                f"Storage: {row['total_storage_mb']:.2f} MB"
            )

    csv_path = "benchmark_results.csv"
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nSaved all results to {csv_path}")
    return rows


if __name__ == "__main__":
    print("Starting SEG2102 MongoDB Security & Performance Benchmark (Real MongoDB)...")
    run_benchmark()
