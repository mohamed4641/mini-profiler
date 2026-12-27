/* prof.c - profiler runtime, linked into the instrumented program.
 *
 * It keeps a tree with one node per call path (a "calling context tree")
 * and a list of events in memory. When the program ends it writes:
 *
 *   path_profiles.txt  calls, inclusive and exclusive time of every path
 *   event_log.txt      every function start and end, with the caller
 *
 * Environment variables:
 *   PROF_PATHS       path profile file name   (default path_profiles.txt)
 *   PROF_LOG         event log file name      (default event_log.txt)
 *   PROF_MAX_EVENTS  events kept for the log  (default 1000000, 0 = no log)
 *
 * Limits: single-threaded programs only; nothing is written on a crash.
 */
#define _POSIX_C_SOURCE 200809L
#include "prof.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

typedef struct prof_node {
    const char *name;
    struct prof_node *parent, *first_child, *next_sibling;
    long long calls;
    long long start_ns;       /* start of the call that is running now */
    long long inclusive_ns;   /* total over all finished calls */
} node_t;

typedef struct {
    long long time_ns;
    const node_t *node;
    int is_start;
} event_t;

static node_t root = { "-", NULL, NULL, NULL, 0, 0, 0 };
static node_t *current = &root;
static event_t *events;
static long long max_events = 1000000, event_count, lost_events;
static long long origin_ns;
static int state;             /* 0 = not started, 1 = recording, 2 = finished */

static long long now_ns(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (long long)t.tv_sec * 1000000000LL + t.tv_nsec;
}

static void fail(const char *message)
{
    fprintf(stderr, "prof: %s\n", message);
    _Exit(3);
}

static void add_event(long long time_ns, const node_t *node, int is_start)
{
    if (event_count < max_events) {
        events[event_count].time_ns = time_ns;
        events[event_count].node = node;
        events[event_count].is_start = is_start;
        event_count++;
    } else {
        lost_events++;
    }
}

static void print_seconds(FILE *f, long long ns, int width)
{
    fprintf(f, "%*lld.%09lld", width - 10, ns / 1000000000LL, ns % 1000000000LL);
}

static void print_path(FILE *f, const node_t *n)
{
    if (n->parent != &root) {
        print_path(f, n->parent);
        fputs(" -> ", f);
    }
    fputs(n->name, f);
}

static void print_profiles(FILE *f, const node_t *n)
{
    const node_t *c;
    long long exclusive = n->inclusive_ns;
    for (c = n->first_child; c; c = c->next_sibling)
        exclusive -= c->inclusive_ns;
    fprintf(f, "%10lld ", n->calls);
    print_seconds(f, n->inclusive_ns, 16);
    fputc(' ', f);
    print_seconds(f, exclusive, 16);
    fputs("  ", f);
    print_path(f, n);
    fputc('\n', f);
    for (c = n->first_child; c; c = c->next_sibling)
        print_profiles(f, c);
}

static FILE *open_output(const char *variable, const char *fallback)
{
    const char *name = getenv(variable);
    FILE *f = fopen(name ? name : fallback, "w");
    if (!f)
        fail("cannot open an output file");
    return f;
}

static void prof_finish(void)
{
    long long i, t = now_ns();
    const node_t *c;
    FILE *f;

    /* If the program called exit(), some functions are still open. */
    while (current != &root) {
        current->inclusive_ns += t - current->start_ns;
        add_event(t, current, 0);
        current = current->parent;
    }
    state = 2;

    f = open_output("PROF_PATHS", "path_profiles.txt");
    fprintf(f, "# %8s %16s %16s  %s\n", "Calls", "Inclusive(s)", "Exclusive(s)", "Path");
    for (c = root.first_child; c; c = c->next_sibling)
        print_profiles(f, c);
    fclose(f);

    if (max_events > 0) {
        f = open_output("PROF_LOG", "event_log.txt");
        fprintf(f, "# %14s  %-5s  %-24s %s\n", "Time(s)", "Event", "Function", "Caller");
        for (i = 0; i < event_count; i++) {
            print_seconds(f, events[i].time_ns - origin_ns, 16);
            fprintf(f, "  %-5s  %-24s %s\n", events[i].is_start ? "Start" : "End",
                    events[i].node->name, events[i].node->parent->name);
        }
        if (lost_events)
            fprintf(f, "# TRUNCATED: %lld more events were not logged\n", lost_events);
        fclose(f);
    }
}

static void prof_begin(void)
{
    const char *limit = getenv("PROF_MAX_EVENTS");
    if (limit)
        max_events = atoll(limit);
    if (max_events > 0) {
        events = (event_t *)malloc((size_t)max_events * sizeof *events);
        if (!events)
            fail("not enough memory for the event log");
    }
    state = 1;
    atexit(prof_finish);
    origin_ns = now_ns();
}

struct prof_node *prof_enter(const char *function)
{
    node_t *n, **link;

    if (state != 1) {
        if (state == 2)
            return NULL;
        prof_begin();
    }

    /* Find the child of the current path with this name, or create it. */
    link = &current->first_child;
    while ((n = *link) != NULL && n->name != function && strcmp(n->name, function) != 0)
        link = &n->next_sibling;
    if (!n) {
        n = (node_t *)calloc(1, sizeof *n);
        if (!n)
            fail("not enough memory for a call path");
        n->name = function;
        n->parent = current;
        *link = n;
    }

    current = n;
    n->calls++;
    /* The clock is read last here and first in prof_exit(), so most of the
     * profiler's own cost is not charged to the measured function. */
    n->start_ns = now_ns();
    add_event(n->start_ns, n, 1);
    return n;
}

void prof_exit(struct prof_node **scope)
{
    long long t = now_ns();
    node_t *n = *scope;
    if (!n || state != 1)
        return;
    n->inclusive_ns += t - n->start_ns;
    add_event(t, n, 0);
    current = n->parent;
}
