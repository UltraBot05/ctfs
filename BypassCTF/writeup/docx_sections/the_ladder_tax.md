# The Ladder Tax
category: Steganography
points: 150
author: jasuskixd
file: The_Ladder_Tax.png
flag: BYPASS_CTF{gr4v17y_h45_n0_jur15d1c710n}
solver: writeup/Writeups_3/Writeups/Ladder_Tax_Solved.zip

## Description
Two exhausted survivors documented the least glamorous part of crossing a ruined city. A Firefly survey team kept the same image as a stack of faulty exposures, with a final route somewhere in the recording.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The PNG is an APNG (960x960, 129 frames). The first frame is the meme. The other 128 frames are tiny patches over two regions, and each patch differs from the base image by a few levels. Eight frames carry mixed "calibration exposures" that hold an instruction panel and two data shards. The remaining 120 frames carry projection views of a hidden 43x43 grid, like a CT scan over the finite field mod 43. Rebuilding the grid, finding a cheapest route through it, and then solving a lattice problem opens two envelopes, the last of which is the flag. Our full solver is `writeup/Writeups_3/Writeups/Ladder_Tax_Solved.zip` (`recover_ladder.py`, then `recover_register.py`; needs numpy, Pillow and python-flint).

### 1. Split the frames
Read the `fcTL` chunks. Frames 1 to 8 cover a 576x176 patch at (64,300) and have delays that are a shuffle of 201 to 208, which gives their read order. Frames 9 to 128 cover a 72x264 patch at (64,128). Their 120 delays use 40 distinct labels out of 1..44, three copies each. Labels 17, 21, 32 and 37 never appear. Averaging frames shows nothing, because the changes are zero-sum per pixel and keep the first three moments flat.

### 2. Unmix the eight exposures
Subtract the base image from each of frames 1 to 8 (red channel, every second pixel). Each pixel's eight deltas are a Hadamard mix of eight bits, so we search the sign vectors in {-1,1}^8 that give magnitude 8 at every pixel. Exactly eight exist, and each one recovers a clean bit plane.

```
hs=[h for h in product((-1,1),repeat=8) if h[0]==-1
    and np.all(abs(np.array(h)@flat)==8)]
S=(np.array(hs)@flat).reshape(8,88,288)>0
```

One plane is a readable text panel: "EIGHT ORTHOGONAL EXPOSURES / UNORDERED", "XOR FOUR PLANES FOR EACH LDR0 AND LDR1", "TAG / U16 BE LENGTH / SHARD / SHA256", and the rules for the projection views. We tried all 70 four-plane subsets, packed each XOR to bytes, and kept the two whose bytes start with `LDR0` or `LDR1` and whose shard matches the trailing SHA-256. `LDR0 + LDR1` is a JSON document with the full scan rules, the route rules and a sealed envelope.

### 3. Read the projection views
In frames 9 to 128 a module is 6x6 pixels, and a bit is 1 where red is above the base. Each frame is 44 rows of 12 bits. The first row holds `a,b` (6 bits each), and row `j` belongs to bin `(a*j+b) mod 43`. For each bin, take the 12-bit value that at least two of the three copies agree on. Where all three disagree, pick the combination that makes the view sum to the common total, 58551.

### 4. Identify slopes and restore the lost views
Labels 1 to 7 are slopes 0 to 6 and label 44 is the row sums. For every other label, its 4th, 5th and 6th moments mod 43 must equal the Lagrange interpolation of the anchor labels' moments at its slope. That gave exactly one slope per label. Four slopes stay missing. The anchors come from the "filter log": the PNG scanline filter-type bytes of the base frame and then frames 201..208, read as base-5 digits. The first 4 digits give the count (250), and each further 8 digits give `(y*43+x)*64+value`. These 250 known cells plus the equal totals give a full-rank linear system for the four missing views. The result is a 43x43 grid of 6-bit values that agrees with every projection.

### 5. Find the route and open the envelopes
The route rules: start (0,0), finish (42,42), steps right or down, a three-cell ladder from cells with bit 4 (right) or bit 5 (down) set, exactly 4 right and 6 down ladders, exactly 22 direction changes, and a stamp sum of 5 mod 11. Minimise primary cost (value mod 16, plus 4 per ladder), then secondary. A dynamic program over (cell, ladders used, direction, changes, stamp) found the optimum, 237 primary and 31603 secondary. The route as compact JSON `[[r,c,ladder],...]` is the key material for the envelope (key SHA-256 of the material, keystream HMAC-SHA256 over a 4-byte counter, verified by SHA-256).

The opened envelope is a second puzzle: six unknown integers mod p = 2^61-1, observed through 36 hash-weighted sums with the low 37 bits dropped, and two of the 36 values replaced. We set it up as a closest-vector problem and solved it with LLL (python-flint). The script tries random 24-of-36 subsets until at most two observations mismatch, which flagged outliers 20 and 27. The six integers as compact JSON open the final envelope, which contains the flag.

### Traps
- Averaging or diffing neighbouring frames shows noise. The structure only appears after the Hadamard unmixing.
- The anchors are not in pixel data. They sit in the PNG filter-type byte of each scanline.
- Some views have bins where all three copies disagree. The common total is what picks the right value.
