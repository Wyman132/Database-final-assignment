import matplotlib.pyplot as plt

configs = ['Baseline\n(Unencrypted)', 'RBAC +\nSHA-256 Integrity', 'RBAC + CSFLE\n(Encrypted)']
write_ops = [98419.02, 98096.82, 89090.57]
read_latency = [43.921, 48.9088, 49.5213]
storage_mb = [6.48, 12.44, 21.43]

plt.rcParams.update({'font.family': 'serif', 'font.size': 10})

# Figure 1: Write Throughput
fig, ax = plt.subplots(figsize=(5, 3.5), dpi=300)
bars = ax.bar(configs, write_ops, color=['#2b5c8f', '#3a8b6f', '#c0392b'], width=0.55)
ax.set_ylabel('Write Throughput (ops/sec)')
ax.set_title('Write Throughput Across Security Configurations (N=50,000)')
ax.set_ylim(0, 115000)
ax.grid(axis='y', linestyle='--', alpha=0.5)
for bar in bars:
    h = bar.get_height()
    ax.text(bar.get_x() + bar.get_width()/2, h + 1800, f'{h:,.0f}', ha='center', va='bottom', fontsize=9)
plt.tight_layout()
plt.savefig('fig1_write_throughput.png', dpi=300)

# Figure 2: Read Query Latency
fig, ax = plt.subplots(figsize=(5, 3.5), dpi=300)
bars = ax.bar(configs, read_latency, color=['#2b5c8f', '#3a8b6f', '#c0392b'], width=0.55)
ax.set_ylabel('Average Read Latency (ms)')
ax.set_title('Point-Query Latency Across Security Configurations')
ax.set_ylim(0, 58)
ax.grid(axis='y', linestyle='--', alpha=0.5)
for bar in bars:
    h = bar.get_height()
    ax.text(bar.get_x() + bar.get_width()/2, h + 1.0, f'{h:.2f} ms', ha='center', va='bottom', fontsize=9)
plt.tight_layout()
plt.savefig('fig2_read_latency.png', dpi=300)

# Figure 3: Storage Overhead
fig, ax = plt.subplots(figsize=(5, 3.5), dpi=300)
bars = ax.bar(configs, storage_mb, color=['#2b5c8f', '#3a8b6f', '#c0392b'], width=0.55)
ax.set_ylabel('Collection Storage Size (MB)')
ax.set_title('Storage Footprint Overhead (N=50,000 Records)')
ax.set_ylim(0, 26)
ax.grid(axis='y', linestyle='--', alpha=0.5)
for bar in bars:
    h = bar.get_height()
    ax.text(bar.get_x() + bar.get_width()/2, h + 0.5, f'{h:.2f} MB', ha='center', va='bottom', fontsize=9)
plt.tight_layout()
plt.savefig('fig3_storage_overhead.png', dpi=300)

print("Done! Created fig1_write_throughput.png, fig2_read_latency.png, fig3_storage_overhead.png")