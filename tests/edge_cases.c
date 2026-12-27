/* Unusual but valid C: a { brace } in a comment, strings, macros, layouts. */
#include <stdio.h>
#include <stdlib.h>
#define BLOCK(x) { sink += (x); }
#define LONG_MACRO(x) \
    { sink += (x); }

struct point { int x, y; };
enum color { RED, GREEN };
static int sink;
static int table[] = { 1, 2, 3 };
int declared_only(int x);

int many_returns(int x)
{
    if (x < 0) return -1;       // } unbalanced in a comment
    switch (x) { case 0: return '{'; case 1: return '"'; }
    return x;
}

static struct point *returns_pointer(struct point *p) { p->x = 1; return p; }

int
split_over_lines(int a,
                 int (*callback)(int),
                 char *s)
{
    BLOCK(a) LONG_MACRO(a)
    return callback(a) + s[0];
}

void does_nothing(void) {}
void nested_exit(void) { does_nothing(); exit(0); }

int main(void)
{
    struct point p = { 0, GREEN };
    char *s = "a \" quote and a }";
    many_returns(-1); many_returns(0); many_returns(5);
    returns_pointer(&p);
    split_over_lines(table[0], many_returns, s);
    puts(s);
    nested_exit();
    return 1;
}
