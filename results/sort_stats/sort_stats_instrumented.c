#include "prof.h"
#line 1 "examples/sort_stats.c"
/* Reads numbers from a text file, sorts them in two ways, prints statistics. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAX_NUMBERS 100000

static int numbers[MAX_NUMBERS], work[MAX_NUMBERS];

int read_numbers(const char *filename)
{ PROF_FUNCTION();
    int n = 0;
    FILE *f = fopen(filename, "r");
    if (!f) {
        fprintf(stderr, "cannot open %s\n", filename);
        exit(1);
    }
    while (n < MAX_NUMBERS && fscanf(f, "%d", &numbers[n]) == 1)
        n++;
    fclose(f);
    return n;
}

void copy_numbers(int n)
{ PROF_FUNCTION();
    memcpy(work, numbers, n * sizeof(int));
}

void swap(int *a, int *b)
{ PROF_FUNCTION();
    int t = *a;
    *a = *b;
    *b = t;
}

/* One pass of bubble sort; returns the number of swaps. */
int bubble_pass(int *a, int last)
{ PROF_FUNCTION();
    int i, swaps = 0;
    for (i = 0; i < last; i++) {
        if (a[i] > a[i + 1]) {
            swap(&a[i], &a[i + 1]);
            swaps++;
        }
    }
    return swaps;
}

void bubble_sort(int *a, int n)
{ PROF_FUNCTION();
    int last;
    for (last = n - 1; last > 0; last--)
        if (bubble_pass(a, last) == 0)
            return;
}

void gap_pass(int *a, int n, int gap)
{ PROF_FUNCTION();
    int i, j;
    for (i = gap; i < n; i++) {
        int value = a[i];
        for (j = i; j >= gap && a[j - gap] > value; j -= gap)
            a[j] = a[j - gap];
        a[j] = value;
    }
}

void shell_sort(int *a, int n)
{ PROF_FUNCTION();
    int gap;
    for (gap = n / 2; gap > 0; gap /= 2)
        gap_pass(a, n, gap);
}

double mean(const int *a, int n)
{ PROF_FUNCTION();
    double sum = 0;
    int i;
    for (i = 0; i < n; i++)
        sum += a[i];
    return sum / n;
}

double median(const int *sorted, int n)
{ PROF_FUNCTION();
    if (n % 2 == 1)
        return sorted[n / 2];
    return (sorted[n / 2 - 1] + sorted[n / 2]) / 2.0;
}

void print_statistics(const int *sorted, int n)
{ PROF_FUNCTION();
    printf("count  %d\nmin    %d\nmax    %d\n", n, sorted[0], sorted[n - 1]);
    printf("mean   %.2f\nmedian %.1f\n", mean(sorted, n), median(sorted, n));
}

int main(int argc, char **argv)
{ PROF_FUNCTION();
    int n;
    if (argc != 2) {
        fprintf(stderr, "usage: sort_stats numbers.txt\n");
        return 1;
    }
    n = read_numbers(argv[1]);
    if (n == 0) {
        fprintf(stderr, "no numbers found\n");
        return 1;
    }
    copy_numbers(n);
    bubble_sort(work, n);
    copy_numbers(n);
    shell_sort(work, n);
    print_statistics(work, n);
    return 0;
}
