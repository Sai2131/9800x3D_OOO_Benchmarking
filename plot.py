import csv
import os
import matplotlib.pyplot as plt

CSV_FILE = "results_part1.csv"
OUT_DIR = "plots"
STREAMS = [1, 2, 3, 4, 6, 8]
W = 70.7

os.makedirs(OUT_DIR, exist_ok=True)

interleaved_n = []
interleaved_ipc = []
peak_ipc = {}
blocked = {}

with open(CSV_FILE, "r", newline="") as f:
    for row in csv.DictReader(f):
        n = int(row["n_streams"])
        L = int(row["block_len"])
        ipc = float(row["ipc_median"])

        if row["sweep"] == "interleaved":
            interleaved_n.append(n)
            interleaved_ipc.append(ipc)
            peak_ipc[n] = ipc
        elif row["sweep"] == "blocked":
            if n not in blocked:
                blocked[n] = ([], [])
            blocked[n][0].append(L)
            blocked[n][1].append(ipc)


plt.figure(figsize=(7, 4.5))
plt.plot(interleaved_n, interleaved_ipc, "-o", label="Measured (L=1)")
plt.plot(interleaved_n, [min(n, 6) for n in interleaved_n], "--", color="gray", label="Ideal 6-ALU Ceiling")
plt.title("Max 0-Dependency Integer Throughput")
plt.xlabel("Streams (N)")
plt.ylabel("IPC")
plt.xticks(interleaved_n)
plt.ylim(0, 6.5)
plt.grid(True, alpha=0.3)
plt.legend()
plt.tight_layout()
plt.savefig(f"{OUT_DIR}/fig1_max_throughput.png", dpi=300)
plt.close()

plt.figure(figsize=(8, 4.8))
for n in STREAMS:
    if n in blocked:
        Ls, ipcs = blocked[n]
        plt.plot(Ls, ipcs, "-o", markersize=4, label=f"N = {n}")

plt.axvline(88, color="gray", linestyle=":", label="ALU Sched (88)")

plt.xscale("log", base=2)
plt.xticks([1, 4, 8, 16, 32, 64, 128, 256, 512, 1024], [1, 4, 8, 16, 32, 64, 128, 256, 512, 1024])
plt.title("Blocks of Dependency Chains vs. IPC")
plt.xlabel("Block Length (L) Before Switching to Next Block (log2 scale)")
plt.ylabel("IPC")
plt.ylim(0.8, 5.7)
plt.grid(True, alpha=0.3)
plt.legend(ncol=2)
plt.tight_layout()
plt.savefig(f"{OUT_DIR}/fig2_blocked_chains.png", dpi=300)
plt.close()

plt.figure(figsize=(7.5, 4.5))
for n in STREAMS:
    if n >= 2 and n in blocked and n in peak_ipc:
        Ls, ipcs = blocked[n]
        pct = [100.0 * ipc / peak_ipc[n] for ipc in ipcs]
        plt.plot(Ls, pct, "-o", markersize=4, label=f"N = {n}")

plt.axhline(100, color="gray", linestyle="--")
plt.xscale("log", base=2)
plt.xticks([1, 4, 8, 16, 32, 64, 128, 256, 512, 1024], [1, 4, 8, 16, 32, 64, 128, 256, 512, 1024])
plt.title("% of IPC Kept at Various Block Lengths")
plt.xlabel("Block Length (log2 scale)")
plt.ylabel("% of Retained IPC")
plt.ylim(15, 112)
plt.grid(True, alpha=0.3)
plt.legend(ncol=2)
plt.tight_layout()
plt.savefig(f"{OUT_DIR}/fig3_retained_ipc.png", dpi=300)
plt.close()

print(f"Saved 3 plots to {OUT_DIR}/")
