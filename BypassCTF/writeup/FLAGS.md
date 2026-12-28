# BYPASS CTF — Solutions (all 3 solved)

## The Last Exposure (Steganography, 100) — SOLVED
**Flag: `BYPASS_CTF{th3_c4m3r4_n3v3r_bl1nk3d}`**

Raw pal8 AVI, 960 frames. Frame 0 = rulebook (hash chain, start tag `9f07be62`, 5 blocks),
frame 900 = audit (end tag `61c61436`). Inserted frames replay an earlier exposure (the HUD
CAP id = exposure index, breaking the CAP=1000+n rule). The diff between an inserted frame and
its genuine exposure = pixels brightened by +4, revealing a hidden block (SEQ/PREV/NEXT/DATA).
Decoy blocks exist. `TAG = SHA256(f"{PREV}|{NN}|{DATA}")[:8]`, NN = 2-digit SEQ.
Chain DATA: `BYPASS_CTF{` | `th3_c4m3r4_` | `n3v3r_` | `bl1nk3d` | `}`.

## The Broken Compass (Cryptography, 150) — SOLVED
**Flag: `BYPASS_CTF{IT_WAS_TURNING_GRILLE_CIPHER_007}`**

Fleissner turning-grille cipher. 7 fragments tile a 20x20 stencil (edge-matching), scars
repaired by the grille rule (exactly 1 hole per rotation-family) -> 100 apertures. Three
letter grids are read through 4 stencil rotations; rotation order comes from the "true"
compass dial (Dial I / WREN; Dial II is a decoy). Chain EMBER -> QUARRY -> CACHE; the final
burst gives NORTH=IT_WAS, EAST=TURNING_GRILLE, SOUTH=CIPHER, WEST=007 (decoys GATE/RADIO/TUNNEL).

## The Vaccine Courier (Cryptography, 100) — SOLVED
**Flag: `BYPASS_CTF{50m3wh3r3_83y0nd_7h3_w4ll}`**

Stage 0: a `VAC4` container holds 5 coding-theory records (extended Hamming, affine Boolean
code, GF(2) basis, convolutional/Viterbi, Berlekamp-Welch over F257) -> recover the native
token (hex), verified by note 1's SHA256:
`d8bfe0cff663d0af055fb88a36b354ba9c312dc13520e652d1a712acb57fe86bd8794e209d0f1d47ea5cb37f4e5263419e`

Then a 22-note "sealed field notes" chain: for note n, key = SHA256(prev_answer || salt);
an HMAC-SHA256 keystream XORs the base64 body; zlib-inflate; SHA256 check. Each note is its
own CTF-grade crypto/forensics puzzle whose exact canonical answer becomes the next note's key.
Note 22's plaintext is the flag. (See The_Vaccine_Courier.txt for all 22 notes.)

## Silver Lake Supply Run (Miscellaneous) — SOLVED
**Flag: `BYPASS_CTF{0n3_m0r3_m1l3_83f0r3_d4wn}`**

Stage 1: 43 chained dockets. key = SHA256(compact JSON of previous answer); stream = BLAKE2s(nonce||u32be ctr, key);
each page's SHA256 checks the answer. Each docket is a DP/graph/optimisation puzzle. Docket 44 = archive token.
Stage 2: SHA256(token) + HMAC-SHA256 stream unseals a zlib archive, which holds a 19-record "second set":
the dispatch token (layered knapsack path read as glyphs) -> SHAKE256('WS'||seq||prev) stream, base85, zlib.
Each record holds 2 puzzles; answers joined by LF key the next. Record 19 = flag. (See Silver_Lake_Supply_Run_Writeup.txt.)

## The Hidden Dungeon — SOLVED
**Flag: `BYPASS_CTF{aab9812637086383aa7f5dd8c363443a}`**

Chunkbase map fragment (Classic + Terrain), mirrored on its diagonal. Matched its biome grid against the seed with cubiomes:
spider dungeon at X -49629, Z 29407. (See Hidden_Dungeon_Writeup.txt.)
