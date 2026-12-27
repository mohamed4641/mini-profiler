#include "prof.h"
#line 1 "examples/lecture_example.c"
/* The example of lecture 3 (slides 29-33): the expected times are known. */
#include <stdio.h>
#include <unistd.h>

int cube(int x)
{ PROF_FUNCTION();
    sleep(2);                   /* simulate a longer computation */
    return x * x * x;
}

int square(int x)
{ PROF_FUNCTION();
    sleep(1);                   /* simulate a shorter computation */
    return x * x;
}

void f1(void)
{ PROF_FUNCTION();
    printf("cube(2) = %d\n", cube(2));
}

void f2(void)
{ PROF_FUNCTION();
    printf("square(2) = %d\n", square(2));
    printf("cube(4) = %d\n", cube(4));
}

int main(void)
{ PROF_FUNCTION();
    f1();
    f2();
    printf("cube(3) = %d\n", cube(3));
    printf("square(4) = %d\n", square(4));
    return 0;
}
