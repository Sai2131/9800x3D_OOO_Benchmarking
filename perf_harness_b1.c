#define _GNU_SOURCE
#include <linux/perf_event.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

extern void bench_loop(uint64_t iters);

static int open_counter(uint64_t config, int group_fd) {
    struct perf_event_attr pe;
    memset(&pe, 0, sizeof(pe));
    pe.type = PERF_TYPE_HARDWARE;
    pe.size = sizeof(pe);
    pe.config = config;
    pe.exclude_kernel = 1;
    pe.exclude_hv = 1;
    if (group_fd == -1) {
        pe.disabled = 1;
    }
    return syscall(__NR_perf_event_open, &pe, 0, -1, group_fd, 0);
}

int main(int argc, char **argv) {
    uint64_t iters = 10000000ULL;
    int core = 4;
    if (argc > 1) iters = strtoull(argv[1], NULL, 10);
    if (argc > 2) core = atoi(argv[2]);

    cpu_set_t set;
    CPU_ZERO(&set);
    CPU_SET(core, &set);
    sched_setaffinity(0, sizeof(set), &set);

    int fd_cyc = open_counter(PERF_COUNT_HW_CPU_CYCLES, -1);
    int fd_ins = open_counter(PERF_COUNT_HW_INSTRUCTIONS, fd_cyc);

    bench_loop(50000);

    struct timespec t0, t1;
    ioctl(fd_cyc, PERF_EVENT_IOC_RESET, PERF_IOC_FLAG_GROUP);
    ioctl(fd_cyc, PERF_EVENT_IOC_ENABLE, PERF_IOC_FLAG_GROUP);
    clock_gettime(CLOCK_MONOTONIC, &t0);

    bench_loop(iters);

    clock_gettime(CLOCK_MONOTONIC, &t1);
    ioctl(fd_cyc, PERF_EVENT_IOC_DISABLE, PERF_IOC_FLAG_GROUP);

    uint64_t cycles = 0, insts = 0;
    if (read(fd_cyc, &cycles, sizeof(cycles)) < 0) return 1;
    if (read(fd_ins, &insts, sizeof(insts)) < 0) return 1;

    double sec = (t1.tv_sec - t0.tv_sec) + (t1.tv_nsec - t0.tv_nsec) * 1e-9;
    double ipc = (double)insts / cycles;
    double ghz = (cycles / sec) * 1e-9;

    printf("iters=%llu cycles=%llu instructions=%llu ipc=%.4f sec=%.4f ghz=%.2f\n",
           (unsigned long long)iters, (unsigned long long)cycles,
           (unsigned long long)insts, ipc, sec, ghz);

    close(fd_ins);
    close(fd_cyc);
    return 0;
}