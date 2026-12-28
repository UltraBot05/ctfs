// locate <seed> <radius in blocks>    needs cubiomes (github.com/Cubitect/cubiomes)
#include "generator.h"
#include <stdio.h>
#include <stdlib.h>

// The map fragment, one letter per 16 px cell (4 blocks), grid starting at pixel (10,15).
// C cold ocean, B beach, T taiga, R bright blue (any non-ocean biome below sea level),
// M green biome cubiomes does not know (any land), X unreadable or under the marker.
enum { ROWS = 46, COLS = 28 };
static const char *T[ROWS] = {
"CCCCCCCCCCCCCCCCCRBBBBBBBBBB",
"CCCCCCCCCCCCCCCCRRRBBBBBBBBB",
"CCCCCCCCCCCCCCCCRRRRRBBBBBBB",
"CCCCCCCCCCCCCCCCCRRRBBBBBBBB",
"CCCCCCCCCCCCCCCCCRRRRRBBBBBB",
"CCCCCCCCCCCCCCCCCRRRRRBBBBRR",
"CCCCCCCCCCCCCCCCCCRRRRRRRRRR",
"CCCCCCCCCCCCCCCCCCRRRRRRRRRR",
"CCCCCCCCCCCCCCCCCCRRRRRRRRRR",
"CCCCCCCCCCCCCCCCCCCRRRRRRRRR",
"CCCCCCCCCCCCCCCCCCCCRRRRRRRR",
"CCCCCCCCCCCCCCCCCCCCRCCRRRRR",
"CCCCCCCCCCCCCCCCCCCCCCCRRRRT",
"CCCCCCCCCCCCCCCCCCCCCCRRRRTT",
"CCCCCCCCCCCCCCCCCCCCCRRRRRTT",
"CCCCCCCCCCCCCCCCCCCCRRRRRRTT",
"CCCCCCCCCCCCCCCCCCRCRRRRRTTT",
"CCCCCCCCCCCCCCCCRRRRRRRRTTTT",
"CCCCCCCCCRRCCCRRRRRRRRRRTTTT",
"CCCCCCCCCRRCCCRRRRRRRRRRTTRT",
"CCCCCCCCRRRRRRRRRRRRRRRRRRRR",
"CCCCCRRRRRRRXXXRRRRRRRRRRRRR",
"CCCCCRRRRRRRXXXRRRRRRRRRRRRR",
"CCCCRRRRRRRRXXXRRRRRRRRRRRRR",
"CCCRRRRRRRRRRRRRRRRRRRRTTTTT",
"CCCCRRRRRRRRRRRRRRRRTTTTTTTT",
"CCCCRRRRRRRRRRRRRRRRRTTTTTTT",
"CCCRRRRRRRRRRRRRRRRRRRTTTTTT",
"CCRRRRRRRRRRRRRRRRRRRRTTTTTT",
"CRRRRRRRRRRRRRRRRRRRRTTTTTTM",
"CRRRRRRRRRRRRRRRRRRRRTXXTTTM",
"RRRRRRRRRRRRRRRRRRRRRRXTTTTM",
"RRRRRRRRRRRRRRRRRRRRRRRXXTMX",
"RRRRRRRRRRRRRRRRRRRRRRRXTMMM",
"RRRRRRRRRRRRRRRRRRRRRRRRMMMM",
"RRRRRRRRRRRRRRRRRRRRRRRTMMMM",
"RRRRRRRRRRRRRRRRRRRRRRRTXMXX",
"RRRRRRRRRRRRRRRRRRRRRRRXXXXX",
"RRRRRRRRRRRRRRRRRRRRTTTTMXXM",
"RRRRRRRRRRRRRRRRRRRTTTTTMXXM",
"RRRRRRRRRRRRRRRRRRRRTTTXXXXM",
"RRRRRRRRRRRRRRRRRRRRRRRXXXXM",
"RRRRRRRRRRRRRRRRRRRRRRRXXRRM",
"RRRRRRRRRRRRRRRRRRRRRRRRRRRM",
"RRRRRRRRRRRRRCRRRRRRRRRRRCCR",
"RRRRRRRRRRRRRCCRRRRRRRRCCCCC"
};

static int ok(char t, int b) {
    switch (t) {
        case 'C': return b == cold_ocean;
        case 'B': return b == beach;
        case 'T': return b == taiga;
        case 'R': return !isOceanic(b);
        case 'M': return !isOceanic(b) && b != river && b != beach;
    }
    return 1;
}

// The image is mirrored on its diagonal: image row -> world X, image column -> world Z.
static int at(const Generator *g, int x, int z, int row, int col) {
    return getBiomeAt(g, 4, x + row, 16, z + col);
}

// Offsets {row,col} from a sample inside the ocean corner. True for every one of the 64 alignments.
static const int SEA[][2]  = {{0,0},{4,4},{0,4},{-4,0},{-4,4},{0,-4}};
static const int LAND[][2] = {{16,4},{-4,16},{16,16},{20,12},{24,16},{28,0},{28,8},{32,0}};
#define LEN(a) (int)(sizeof(a) / sizeof(*(a)))

static int layout(const Generator *g, int x, int z) {
    double t = sampleDoublePerlin(&g->bn.climate[NP_TEMPERATURE], x, 0, z);
    double c = sampleDoublePerlin(&g->bn.climate[NP_CONTINENTALNESS], x, 0, z);
    if (t < -0.50 || t > -0.10 || c < -0.52 || c > -0.12) return 0;   // cheap test before full biomes
    for (int i = 0; i < LEN(SEA); i++)  if (at(g, x, z, SEA[i][0], SEA[i][1]) != cold_ocean) return 0;
    for (int i = 0; i < LEN(LAND); i++) if (isOceanic(at(g, x, z, LAND[i][0], LAND[i][1]))) return 0;
    return 1;
}

int main(int argc, char **argv) {
    if (argc != 3) return fprintf(stderr, "usage: locate <seed> <radius>\n"), 1;
    int64_t seed = strtoll(argv[1], 0, 10);
    int R = atoi(argv[2]) / 4, order[ROWS*COLS], n = 0;
    for (int k = 0; k < ROWS*COLS; k++) {           // visit cells scattered, so a wrong spot fails early
        int j = k * 577 % (ROWS*COLS);
        if (T[j/COLS][j%COLS] != 'X') order[n++] = j;
    }
    #pragma omp parallel
    {
        Generator g;
        setupGenerator(&g, MC_1_21, 0);
        applySeed(&g, DIM_OVERWORLD, (uint64_t)seed);
        #pragma omp for schedule(dynamic, 4)
        for (int x = -R; x < R; x += 8) for (int z = -R; z < R; z += 8) {
            if (!layout(&g, x, z)) continue;
            for (int a = 0; a < 8; a++) for (int b = 0; b < 8; b++) {
                int x0 = x - 4 - a, z0 = z - 4 - b, bad = 0, k;
                for (k = 0; k < n && bad <= 4 + k * 0.05; k++)
                    bad += !ok(T[order[k]/COLS][order[k]%COLS], at(&g, x0, z0, order[k]/COLS, order[k]%COLS));
                // marker is at pixel (230,380): (380-15)/4 = 91 blocks down, (230-10)/4 = 55 across
                if (k == n)
                    #pragma omp critical
                    printf("%.1f%%  X %d  Z %d\n", 100.0 * (n - bad) / n, x0*4 + 91, z0*4 + 55);
            }
        }
    }
}
