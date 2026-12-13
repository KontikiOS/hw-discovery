/* SPDX-License-Identifier: MIT */
/* K2 EPDC adaptation prototype (hw-discovery): run INIT/DU/GC16/A2
 * sequences from a WBF through the glassine-epd host engine (built
 * separately, epd-engine.h on the include path) over test images, and
 * check that levels converge to the submitted content.
 * Build: cc -I<glassine-epd>/src -o k2_epd_sim k2_epd_sim.c \
 *            <glassine-epd>/src/epd-engine.c -lm -lpthread
 * Run:   GLASSINE_CLAIM_STATE=arrays ./k2_epd_sim FILE.wbf
 */
#include <stdlib.h>
#include <string.h>
#include "epd-engine.h"

static epd_engine E;
static uint8_t *scr;
static epd_rect all = { 0, 0, EPD_W, EPD_H };

static void fill(int kind)
{
    for (int y = 0; y < EPD_H; y++)
        for (int x = 0; x < EPD_W; x++) {
            int v;
            switch (kind) {
            case 0: v = ((x / 8) ^ (y / 8)) & 1 ? 0 : 255; break;          /* checker */
            case 1: v = (x / 12) % 3 == 0 && (y / 40) % 3 != 0 ? 0 : 255; break; /* text */
            default: v = (x * 255) / EPD_W; break;                          /* gradient */
            }
            scr[(size_t)y * EPD_W + x] = (uint8_t)v;
        }
}

static int drain(void)
{
    int n = 0;
    while (epd_schedule(&E)) { epd_advance(&E, NULL, NULL); n++; }
    return n;
}

static int bad(const char *what, int frames)
{
    long d = 0;
    for (size_t i = 0; i < EPD_NPX; i++) d += E.level[i] != epd_px_target(&E, i);
    printf("  %-4s frames %4d, not converged %ld px (%.3f%%)\n", what, frames, d, 100.0 * d / EPD_NPX);
    return d != 0;
}

int main(int argc, char **argv)
{
    if (argc < 2) return 2;
    FILE *f = fopen(argv[1], "rb");
    if (!f) return 2;
    fseek(f, 0, SEEK_END); size_t n = (size_t)ftell(f); fseek(f, 0, SEEK_SET);
    uint8_t *w = malloc(n);
    if (fread(w, 1, n, f) != n) return 2;
    fclose(f);
    if (epd_init(&E, w, n, 24)) { fprintf(stderr, "wbf load failed\n"); return 2; }
    scr = malloc((size_t)EPD_W * EPD_H);
    epd_set_content(&E, scr, EPD_W);

    int fails = 0;
    for (int kind = 0; kind < 3; kind++) {
        static const char *img[] = { "checker", "text", "gradient" };
        printf("%s:\n", img[kind]);
        memset(scr, 255, (size_t)EPD_W * EPD_H);
        int fi = epd_submit(&E, all, EPD_INIT, 1); printf("  INIT frames %d\n", drain());
        fill(kind);
        epd_submit(&E, all, EPD_DU, 0);   fails += bad("DU", drain());
        fill(kind == 2 ? 0 : 2);
        epd_submit(&E, all, EPD_GC16, 0); fails += bad("GC16", drain());
        fill(1);
        epd_submit(&E, all, EPD_A2, 0);   fails += bad("A2", drain());
    }
    printf("%s\n", fails ? "MISMATCH" : "all modes converge");
    return fails != 0;
}
