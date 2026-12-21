import csv
from collections import defaultdict
import matplotlib.pyplot as plt

LABELS = {
    "baseline": "Baseline (Unencrypted)",
    "rbac_tls": "RBAC + SHA-256 Integrity",
    "field_encrypted": "RBAC + AES-256-GCM (CSFLE)",
}
COLORS = {
    "baseline": "#2b5c8f",
    "rbac_tls": "#3a8b6f",
    "field_encrypted": "#c0392b",
}

data = defaultdict(dict)
scales = set()

with open("benchmark_results.csv", "r") as f:
    for row in csv.DictReader(f):
        n = int(row["dataset_size"])
        m = row["mode"]
        scales.add(n)
        data[m][n] = {k: float(v) for k, v in row.items() if k not in ("mode", "dataset_size")}

scales = sorted(scales)
max_n = max(scales)
plt.rcParams.update({"font.family": "serif", "font.size": 10})

# Figure 1: Write Throughput at max scale (100K)
fig, ax = plt.subplots(figsize=(5.5, 3.6), dpi=300)
modes = ["baseline", "rbac_tls", "field_encrypted"]
x_labels = [LABELS[m].replace(" (", "\n(") for m in modes]
vals = [data[m][max_n]["write_ops_per_sec"] for m in modes]
bars = ax.bar(x_labels, vals, color=[COLORS[m] for m in modes], width=0.52)
ax.set_ylabel("Write Throughput (ops/sec)")
ax.set_title(f"Write Throughput Across Configurations (N = {max_n:,})")
ax.set_ylim(0, max(vals) * 1.18)
ax.grid(axis="y", linestyle="--", alpha=0.5)
for bar in bars:
    h = bar.get_height()
    ax.text(bar.get_x() + bar.get_width() / 2, h + max(vals) * 0.02, f"{h:,.0f}", ha="center", va="bottom", fontsize=9)
plt.tight_layout()
plt.savefig("fig1_write_throughput.png", dpi=300)

# Figure 2: Read Query Latency vs. Dataset Size (Scalability)
fig, ax = plt.subplots(figsize=(5.5, 3.6), dpi=300)
for m in modes:
    y = [data[m][n]["avg_read_latency_ms"] for n in scales]
    ax.plot(scales, y, marker="o", linewidth=2, color=COLORS[m], label=LABELS[m])
ax.set_xlabel("Dataset Size (number of records)")
ax.set_ylabel("Average Read Latency (ms)")
ax.set_title("Point-Query Latency Scaling (10K–100K Records)")
ax.set_xticks(scales)
ax.set_xticklabels([f"{n // 1000}K" for n in scales])
ax.grid(True, linestyle="--", alpha=0.5)
ax.legend(fontsize=8)
plt.tight_layout()
plt.savefig("fig2_read_latency_scaling.png", dpi=300)

# Figure 3: Storage Overhead & CPU Utilization at max scale
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 3.4), dpi=300)

stor = [data[m][max_n]["total_storage_mb"] for m in modes]
b1 = ax1.bar(["Baseline", "RBAC+\nSHA-256", "AES-256\nCSFLE"], stor, color=[COLORS[m] for m in modes], width=0.55)
ax1.set_ylabel("Total Storage Size (MB)")
ax1.set_title(f"Storage Size (N = {max_n:,})")
ax1.set_ylim(0, max(stor) * 1.2)
ax1.grid(axis="y", linestyle="--", alpha=0.5)
for bar in b1:
    h = bar.get_height()
    ax1.text(bar.get_x() + bar.get_width() / 2, h + max(stor) * 0.025, f"{h:.2f}", ha="center", va="bottom", fontsize=8)

cpu = [data[m][max_n]["cpu_percent"] for m in modes]
b2 = ax2.bar(["Baseline", "RBAC+\nSHA-256", "AES-256\nCSFLE"], cpu, color=[COLORS[m] for m in modes], width=0.55)
ax2.set_ylabel("CPU Utilization (%)")
ax2.set_title(f"Write CPU Usage (N = {max_n:,})")
ax2.set_ylim(0, max(cpu) * 1.22 if max(cpu) > 0 else 100)
ax2.grid(axis="y", linestyle="--", alpha=0.5)
for bar in b2:
    h = bar.get_height()
    ax2.text(bar.get_x() + bar.get_width() / 2, h + (max(cpu) * 0.025 if max(cpu) > 0 else 2), f"{h:.1f}%", ha="center", va="bottom", fontsize=8)

plt.tight_layout()
plt.savefig("fig3_storage_cpu_overhead.png", dpi=300)
print("Done! Generated fig1_write_throughput.png, fig2_read_latency_scaling.png, fig3_storage_cpu_overhead.png")
