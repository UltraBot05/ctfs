# The Hidden Dungeon
category: Miscellaneous
points: 200
author: jasuskixd
file: none
flag: BYPASS_CTF{aab9812637086383aa7f5dd8c363443a}
full: writeup/Hidden_Dungeon_Writeup.txt
solver: writeup/Hidden Dungeon

## Description
A faded Firefly transmission speaks of a dungeon hidden somewhere beyond the quarantine zone. The signal is gone, the coordinates lost. Recover its location before the trail goes cold.

Flag format: BYPASS_CTF{<32 lowercase hex>}

http://20.207.193.56:8787

## Solution
### Overview
The site gave a Minecraft world seed, the version (Java 26.4) and a map fragment with a dungeon marker at its centre, and asked for the dungeon's X and Z. Every "New challenge" made a new seed and map, so the values here are for our seed `1915758981797387647`. The fragment is a Chunkbase seed map in Classic colours with Terrain on, mirrored on its diagonal. We read it as a biome grid and searched the seed for that pattern with cubiomes. Our solver is `writeup/Hidden Dungeon/locate.c`.

### 1. Read the image as a biome grid
The image is 460 x 760 pixels. Colour edges fall every 16 px, starting at x = 10 and y = 15.

| Colour | Biome |
|---|---|
| (32,32,112) | cold ocean |
| (250,222,85) | beach |
| (11,102,89) | taiga |
| (0,0,255) | river, or any land below sea level |
| dark green | a biome cubiomes does not have, treated as any land |

Terrain mode darkens or lightens each colour, so we matched each cell to the palette colour whose dark-to-light line it sits on. We typed the result into `locate.c` as a 46 x 28 letter grid, with `X` for unreadable cells and the marker.

### 2. Scale and marker offset
One 16 px cell is one biome cell, which is 4 blocks, because Minecraft stores biomes in 4-block cells and that is the smallest square in the image. The marker sits at the image centre, pixel (230,380):

```
(380 - 15) / 4 = 91 blocks down
(230 - 10) / 4 = 55 blocks across
```

### 3. Undo the mirror
The image as given matched nowhere within 300,000 blocks. Chunkbase lights terrain from the top left, and so does this image. Of the rotated and flipped versions, only the diagonal mirror keeps the light there, so image down is world +X and image across is world +Z.

### 4. Search the seed
`locate.c` samples the world every 8 biome cells and skips points whose temperature and continentalness rule out cold ocean. It then checks a few fixed offsets (ocean in one corner, land on the other sides). For the survivors it tries all 64 alignments and compares every readable cell, stopping early on a bad one. Build it from the `writeup` folder with cubiomes cloned into `cubiomes/` (about 10 seconds on 22 threads).

```
gcc -O3 -fwrapv -fopenmp -o locate.exe "Hidden Dungeon/locate.c" \
    cubiomes/generator.c cubiomes/layers.c cubiomes/biomenoise.c \
    cubiomes/biomes.c cubiomes/noise.c -Icubiomes -lm
./locate.exe 1915758981797387647 60000
100.0%  X -49629  Z 29407
 96.8%  X -49633  Z 29407
```

All 1261 readable cells match at X -49629, Z 29407, and a one-cell shift lowers the score. Chunkbase shows `Dungeon (Spider)` at X -49629, Y -15, Z 29407. The server accepted those coordinates and returned the flag.

### Traps
- Bright blue is not only river. With Terrain on, any land biome below sea level is drawn in river blue.
- Teal is taiga, not warm ocean.
- High scores can be wrong. Water fills most of the fragment, so unrelated coasts score over 90%. Look for about 100% that drops when shifted.
- cubiomes stops at 1.21. The coast, beach and taiga still match 26.4. Only the new green biome is missing, so it is matched as any land.
