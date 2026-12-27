/* Calls a small function many times and prints the time per call in ns.
 * Used by scripts/evaluate.py, with and without instrumentation. */
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

__attribute__((noinline)) unsigned leaf(unsigned x, int work)
{
    int i;
    for (i = 0; i < work; i++)
        x = x * 1664525u + 1013904223u;
    return x;
}

int main(int argc, char **argv)
{
    long i, calls = argc > 1 ? atol(argv[1]) : 1000;
    int work = argc > 2 ? atoi(argv[2]) : 10;
    unsigned x = 1;
    struct timespec a, b;
    clock_gettime(CLOCK_MONOTONIC, &a);
    for (i = 0; i < calls; i++)
        x = leaf(x, work);
    clock_gettime(CLOCK_MONOTONIC, &b);
    fprintf(stderr, "checksum %u\n", x);
    printf("%.3f\n", ((b.tv_sec - a.tv_sec) * 1e9 + (b.tv_nsec - a.tv_nsec)) / calls);
    return 0;
}
