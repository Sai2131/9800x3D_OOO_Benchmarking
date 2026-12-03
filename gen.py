import csv
import math
import os
import subprocess

PERF_HARNESS = "perf_harness_b1.c"
OUT_CSV = "results_part1.csv"
CORE = 4
RUNS = 3
TARGET_OPS = 500000000
MIN_OPS_ITER = 512

INTERLEAVED_N = [1, 2, 3, 4, 5, 6, 7, 8]
BLOCKED_N = [1, 2, 3, 4, 5, 6, 7, 8]
BLOCKED_L = [1, 4, 8, 16, 32, 48, 64, 72, 80, 88, 96, 112,125, 140, 150, 175, 200, 256, 300, 400, 512, 768, 1024]
REGS_64 = ["%rax", "%rcx", "%rdx", "%rsi", "%r8", "%r9", "%r10", "%r11"]
REGS_32 = ["%eax", "%ecx", "%edx", "%esi", "%r8d", "%r9d", "%r10d", "%r11d"]


def make_asm(n_streams, block_len):
    pattern_ops = n_streams * block_len
    repeats = max(1, math.ceil(MIN_OPS_ITER / pattern_ops))
    ops_per_iter = repeats * pattern_ops

    lines = [".text", ".globl bench_loop", ".p2align 6", "bench_loop:"]
    for i in range(n_streams):
        lines.append(f"    xor {REGS_32[i]}, {REGS_32[i]}")

    lines.extend([".p2align 6", ".Lloop:", f"    .rept {repeats}"])
    for i in range(n_streams):
        lines.append(f"        .rept {block_len}")
        lines.append(f"            add $1, {REGS_64[i]}")
        lines.append("        .endr")
    lines.extend([
        "    .endr",
        "    sub $1, %rdi",
        "    jne .Lloop",
        "    ret",
        '.section .note.GNU-stack,"",@progbits',
        "",
    ])
    return "\n".join(lines), ops_per_iter


def run_once(bin_path, iters):
    proc = subprocess.run(
        [bin_path, str(iters), str(CORE)],
        capture_output=True,
        text=True,
        check=True,
    )
    vals = {}
    for token in proc.stdout.strip().split():
        k, v = token.split("=")
        vals[k] = v
    return {
        "cycles": int(vals["cycles"]),
        "instructions": int(vals["instructions"]),
        "ipc": float(vals["ipc"]),
        "sec": float(vals["sec"]),
        "ghz": float(vals["ghz"]),
    }


def main():
    os.makedirs("build", exist_ok=True)
    obj = "build/perf_harness_b1.o"
    asm_path = "build/benchmark.s"
    bin_path = "build/bench"

    subprocess.run(["gcc", "-O1", "-c", PERF_HARNESS, "-o", obj], check=True)

    jobs = []
    for n in INTERLEAVED_N:
        jobs.append(("interleaved", n, 1))
    for n in BLOCKED_N:
        for length in BLOCKED_L:
            jobs.append(("blocked", n, length))

    fields = [
        "sweep", "n_streams", "block_len", "ops_per_iter", "iters",
        "ipc_median", "ipc_min", "ipc_max", "cycles_median",
        "instructions_median", "ghz_median", "sec_median",
    ]

    with open(OUT_CSV, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()

        for sweep, n, length in jobs:
            asm_code, ops_per_iter = make_asm(n, length)
            with open(asm_path, "w") as af:
                af.write(asm_code)
            subprocess.run(["gcc", "-O1", obj, asm_path, "-o", bin_path], check=True)

            iters = max(1000, TARGET_OPS // ops_per_iter)
            samples = []
            for _ in range(RUNS):
                samples.append(run_once(bin_path, iters))
            samples.sort(key=lambda r: r["ipc"])
            med = samples[RUNS // 2]

            writer.writerow({
                "sweep": sweep,
                "n_streams": n,
                "block_len": length,
                "ops_per_iter": ops_per_iter,
                "iters": iters,
                "ipc_median": f"{med['ipc']:.4f}",
                "ipc_min": f"{samples[0]['ipc']:.4f}",
                "ipc_max": f"{samples[-1]['ipc']:.4f}",
                "cycles_median": med["cycles"],
                "instructions_median": med["instructions"],
                "ghz_median": f"{med['ghz']:.2f}",
                "sec_median": f"{med['sec']:.4f}",
            })
            f.flush()
            print(f"{sweep:<11} N={n} L={length:<4} ipc={med['ipc']:.4f} ghz={med['ghz']:.2f}")


if __name__ == "__main__":
    main()