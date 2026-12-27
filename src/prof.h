/* prof.h - instrumentation interface.
 *
 * PROF_FUNCTION(); is placed as the first statement of a function.
 * It records a "Start" event immediately, and an "End" event when the
 * function is left, whichever return statement is used. This works through
 * the "cleanup" attribute of GCC, Clang and MinGW: the compiler calls
 * prof_exit() automatically when the variable goes out of scope.
 */
#ifndef PROF_H
#define PROF_H

#ifdef __cplusplus
extern "C" {
#endif

struct prof_node;                       /* one call path, see prof.c */
struct prof_node *prof_enter(const char *function);
void prof_exit(struct prof_node **scope);

#ifdef __cplusplus
}
#endif

#define PROF_FUNCTION() \
    struct prof_node *prof_scope_ __attribute__((cleanup(prof_exit), unused)) = \
        prof_enter(__func__)

#endif
