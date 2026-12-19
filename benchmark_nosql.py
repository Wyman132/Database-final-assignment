import time
import os
import hashlib
import psutil
import mongomock
from pymongo import ASCENDING
from cryptography.fernet import Fernet

# 1. Setup MongoDB Connection (Ensure MongoDB is running locally on port 27017)
client = mongomock.MongoClient()
db = client["seg2102_research"]

# Encryption Key (AES-128-CBC + HMAC-SHA256 via Fernet)
encryption_key = Fernet.generate_key()
cipher = Fernet(encryption_key)

def generate_record(i, mode="baseline"):
    """Generates a synthetic record under three security configurations."""
    ssn = f"990101-10-{i:04d}"
    diagnosis = f"Condition_Type_{i % 25}"
    
    record = {
        "record_id": i,
        "department": f"Dept_{i % 10}",
        "timestamp": time.time(),
        "ssn": ssn,
        "diagnosis": diagnosis
    }
    
    if mode == "rbac_integrity":
        # Adds SHA-256 integrity checksum + RBAC metadata tag
        raw_str = f"{i}|{ssn}|{diagnosis}".encode()
        record["integrity_hash"] = hashlib.sha256(raw_str).hexdigest()
        record["access_role"] = "clinician_read_write"
        
    elif mode == "field_encrypted":
        # Encrypts sensitive fields client-side + adds integrity hash
        record["ssn"] = cipher.encrypt(ssn.encode()).decode()
        record["diagnosis"] = cipher.encrypt(diagnosis.encode()).decode()
        raw_str = f"{i}|{record['ssn']}|{record['diagnosis']}".encode()
        record["integrity_hash"] = hashlib.sha256(raw_str).hexdigest()
        record["access_role"] = "encrypted_vault_only"
        
    return record

def run_benchmark(num_records=50000, num_queries=500):
    modes = ["baseline", "rbac_integrity", "field_encrypted"]
    results = {}

    for mode in modes:
        col_name = f"records_{mode}"
        db.drop_collection(col_name)
        col = db[col_name]
        
        # Create index on record_id and ssn (Note: encrypted SSN index cannot match plaintext)
        col.create_index([("record_id", ASCENDING)])
        col.create_index([("ssn", ASCENDING)])
        
        # --- BENCHMARK 1: WRITE THROUGHPUT ---
        batch = [generate_record(i, mode) for i in range(num_records)]
        start_write = time.perf_counter()
        col.insert_many(batch)
        write_time = time.perf_counter() - start_write
        write_ops = num_records / write_time
        
        # --- BENCHMARK 2: POINT QUERY LATENCY ---
        latencies = []
        for q in range(num_queries):
            target_id = (q * 97) % num_records
            t0 = time.perf_counter()
            doc = col.find_one({"record_id": target_id})
            if mode == "field_encrypted" and doc:
                # Client-side decryption overhead
                _ = cipher.decrypt(doc["ssn"].encode()).decode()
                _ = cipher.decrypt(doc["diagnosis"].encode()).decode()
            latencies.append((time.perf_counter() - t0) * 1000) # ms
            
        avg_latency = sum(latencies) / len(latencies)
        
        # --- BENCHMARK 3: STORAGE SIZE ---
        import json
        storage_mb = sum(len(json.dumps(d).encode('utf-8')) for d in col.find({}, {"_id": 0})) / (1024 * 1024)
        
        results[mode] = {
            "write_ops_per_sec": round(write_ops, 2),
            "avg_read_latency_ms": round(avg_latency, 4),
            "storage_mb": round(storage_mb, 2)
        }
        print(f"[{mode.upper()}] Write: {results[mode]['write_ops_per_sec']} ops/s | "
              f"Read: {results[mode]['avg_read_latency_ms']} ms | "
              f"Storage: {results[mode]['storage_mb']} MB")

    return results

if __name__ == "__main__":
    print("Starting SEG2102 MongoDB Security & Performance Benchmark...")
    run_benchmark(num_records=50000, num_queries=1000)