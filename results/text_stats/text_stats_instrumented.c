#include "prof.h"
#line 1 "examples/text_stats.c"
/* Reads a text file and counts lines, words, letters and the longest word. */
#include <ctype.h>
#include <stdio.h>
#include <string.h>

#define MAX_LINE 1024

static int lines, words, letters;
static char longest[MAX_LINE];

int count_letters(const char *word)
{ PROF_FUNCTION();
    int n = 0;
    for (; *word; word++)
        if (isalpha((unsigned char)*word))
            n++;
    return n;
}

void check_longest(const char *word)
{ PROF_FUNCTION();
    if (strlen(word) > strlen(longest))
        strcpy(longest, word);
}

void process_word(const char *word)
{ PROF_FUNCTION();
    words++;
    letters += count_letters(word);
    check_longest(word);
}

void process_line(char *line)
{ PROF_FUNCTION();
    char *word;
    lines++;
    for (word = strtok(line, " \t\r\n"); word; word = strtok(NULL, " \t\r\n"))
        process_word(word);
}

int process_file(const char *filename)
{ PROF_FUNCTION();
    char line[MAX_LINE];
    FILE *f = fopen(filename, "r");
    if (!f)
        return 0;
    while (fgets(line, sizeof line, f))
        process_line(line);
    fclose(f);
    return 1;
}

void print_results(void)
{ PROF_FUNCTION();
    printf("lines   %d\nwords   %d\nletters %d\nlongest %s\n",
           lines, words, letters, longest);
}

int main(int argc, char **argv)
{ PROF_FUNCTION();
    if (argc != 2 || !process_file(argv[1])) {
        fprintf(stderr, "usage: text_stats text.txt\n");
        return 1;
    }
    print_results();
    return 0;
}
