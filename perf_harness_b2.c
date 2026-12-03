#define _GNU_SOURCE
#include <linux/perf_event.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

typedef struct Node {
    struct Node *next;
    char pad[56];
} Node;

extern void *bench_ptr(uint64_t iters, void *head);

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
    size_t size_kb = 262144ULL;
    uint64_t iters = 200000ULL;
    int hugepages = 1;
    int core = 4;
    if (argc > 1) size_kb = strtoull(argv[1], NULL, 10);
    if (argc > 2) iters = strtoull(argv[2], NULL, 10);
    if (argc > 3) hugepages = atoi(argv[3]);
    if (argc > 4) core = atoi(argv[4]);

    cpu_set_t set;
    CPU_ZERO(&set);
    CPU_SET(core, &set);
    sched_setaffinity(0, sizeof(set), &set);

    size_t bytes = size_kb * 1024ULL;
    size_t n = bytes / sizeof(Node);

    void *raw = NULL;
    if (posix_memalign(&raw, 2 * 1024 * 1024, bytes) != 0) return 1;
    if (hugepages) {
        madvise(raw, bytes, MADV_HUGEPAGE);
    } else {
        madvise(raw, bytes, MADV_NOHUGEPAGE);
    }

    Node *nodes = raw;
    size_t *order = malloc(n * sizeof(size_t));
    if (!order) return 1;

    srand(42);
    for (size_t i = 0; i < n; i++) order[i] = i;
    for (size_t i = n - 1; i > 0; i--) {
        size_t j = (size_t)rand() % (i + 1);
        size_t tmp = order[i];
        order[i] = order[j];
        order[j] = tmp;
    }
    for (size_t i = 0; i < n; i++) {
        nodes[order[i]].next = &nodes[order[(i + 1) % n]];
    }
    free(order);

    int fd_cyc = open_counter(PERF_COUNT_HW_CPU_CYCLES, -1);
    int fd_ins = open_counter(PERF_COUNT_HW_INSTRUCTIONS, fd_cyc);

    void *p = bench_ptr(2000, &nodes[0]);

    struct timespec t0, t1;
    ioctl(fd_cyc, PERF_EVENT_IOC_RESET, PERF_IOC_FLAG_GROUP);
    ioctl(fd_cyc, PERF_EVENT_IOC_ENABLE, PERF_IOC_FLAG_GROUP);
    clock_gettime(CLOCK_MONOTONIC, &t0);

    p = bench_ptr(iters, p);

    clock_gettime(CLOCK_MONOTONIC, &t1);
    ioctl(fd_cyc, PERF_EVENT_IOC_DISABLE, PERF_IOC_FLAG_GROUP);

    uint64_t cycles = 0, insts = 0;
    if (read(fd_cyc, &cycles, sizeof(cycles)) < 0) return 1;
    if (read(fd_ins, &insts, sizeof(insts)) < 0) return 1;
    if (p == NULL) return 1;

    double sec = (t1.tv_sec - t0.tv_sec) + (t1.tv_nsec - t0.tv_nsec) * 1e-9;
    double loads = (double)iters * 64.0;

    printf("size_kb=%zu hugepages=%d cycles=%llu instructions=%llu ipc=%.5f cycles_per_load=%.2f ns_per_load=%.2f ghz=%.2f\n",
           size_kb, hugepages, (unsigned long long)cycles, (unsigned long long)insts,
           (double)insts / cycles, cycles / loads, (sec * 1e9) / loads, (cycles / sec) * 1e-9);

    close(fd_ins);
    close(fd_cyc);
    free(nodes);
    return 0;
}