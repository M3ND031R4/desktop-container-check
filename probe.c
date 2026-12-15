#include <stdio.h>
#include <string.h>
#include <unistd.h>

/* Tiny self-contained process for a local, network-free container. */
int main(int argc, char **argv) {
    if (argc == 2 && strcmp(argv[1], "finish") == 0) {
        FILE *f = fopen("/done", "wx");
        return f == NULL || fclose(f) != 0;
    }
    if (argc == 2 && strcmp(argv[1], "check") == 0) {
        printf("sum=%d\n", 3 + 5);
        return 0;
    }
    if (argc != 1) return 2;
    FILE *out = fopen("/result.txt", "wx");
    if (out == NULL) return 3;
    if (fprintf(out, "sum=%d\n", 3 + 5) < 0 || fclose(out)) return 4;
    puts("sum=8");
    fflush(stdout);
    for (int n = 0; n < 140; ++n) {
        if (access("/done", F_OK) == 0) return 0;
        sleep(1);
    }
    return 5;
}
