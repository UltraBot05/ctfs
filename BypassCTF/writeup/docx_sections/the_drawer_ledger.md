# The Drawer Ledger
category: Steganography
points: 150
author: jasuskixd
file: The_Drawer_Ledger.png
flag: BYPASS_CTF{l457_5p00n_54v3d_c1v1l1z4710n}
full: writeup/The_Drawer_Ledger_Writeup.txt

## Description
Firefly scavengers kept a running joke about the treasures they rescued from abandoned offices. The archive clerk's duplicate-colored filing labels were shuffled during a blackout, and the inventory registers still disagree. With the final supply run approaching, recover the one selection worth saving.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The PNG is a 2304x2304 indexed (mode `P`) image. Its 256-entry palette holds only 64 distinct colours, each repeated four times, so the choice between four identical entries hides two bits per pixel. That hidden layer holds an instruction panel and a scrambled 208x208 grid. The grid decodes to a `DRWR` payload describing three 16x16 Latin-square style grids, an exact-cover selection and a Reed-Muller decoding stage. Each stage keys the next envelope. Our full solver is printed in `writeup/The_Drawer_Ledger_Writeup.txt` (Pillow and NumPy only).

### 1. Reveal the panel
Use the original PNG. Any RGB conversion or screenshot destroys the palette indices. We grouped palette entries by RGB value and ranked the four aliases in each group by how often they occur. Drawing rank times 85 as grey shows an instruction panel at the top and a square of noise.

### 2. Recover the four inks
The panel describes a 208x208 grid of 8x8 cells starting at pixel (x=320, y=624). Every pixel in a cell uses the same logical ink, but the alias order differs per colour, so sorting aliases by index does not work. We joined all palette indices seen inside one cell with union-find. That leaves exactly four groups of 64 entries, which are the symbols 0 to 3.

### Scrambling rule

```
Y[i,j] = R[i](C[j](X[i,j]))
```

The panel states this rule: R and C are per-row and per-column permutations of the four symbols, with R[0] the identity, so undoing it means recovering 416 permutations.

### 3. Undo the row and column permutations
The upper-left 16x16 cells are an anchor whose true symbol is `sha256(json [i,j])[0] % 4`. Constraint propagation over the 24 possible permutations fixes R and C inside the anchor. For later rows the first eight positions are known (`X[i,j] = j % 4`), and likewise for later columns (`X[i,j] = i % 4`), which fixes the rest. After unscrambling, rail positions 8 to 11 give each row and column index in base 4, and positions 12 to 15 are checks (sum mod 4, XOR, then constants 3 and 2). All 192 row and 192 column checks passed. Sorting the inner 192x192 grid by those indices and packing four base-4 digits per byte gives bytes starting `DRWR`, a u16 length, a JSON header and 256 nine-byte records.

### 4. Solve the three grids
Each record gives group ids for grids A, B and C, a 16-bit candidate mask per grid and a relation value with `(3A + 5B + 7C + AB + BC + CA) % 13 = relation`. Each grid needs every symbol once per row, column and group, and every pair of grids must be orthogonal. A generic search was slow, so we tested an XOR Latin square model: each row and column gets a 4-bit label, and the symbol is a relabelling of `row ^ col`. Balanced bit patterns (C(15,8) = 6435 per side) filtered by "eight ones per group" left exactly 15 valid coordinate functions per grid. Four independent ones give the labels, and intersecting the masks of the 16 cells sharing each XOR value pins one symbol each. The grids matched the header's `grid_sha256`.

### 5. Pick the cheapest selection
We need 16 cells covering each value of eight categories exactly once: row, column, group A/B/C and symbol A/B/C. We encoded each cell as a 128-bit mask and ran an exact-cover search that branches on the requirement with the fewest options and prunes above the header's minimum. The result had cost 467324, equal to the stated minimum. The grids plus the selected `[r,c,A,B,C,gA,gB,gC]` rows, as compact JSON, form the key material (key SHA-256 of the material, keystream HMAC-SHA256 over a 4-byte big-endian counter).

### 6. Decode the Boolean function
The first envelope gives a 10-input Boolean function of degree at most 4 in three shuffled truth-table views. View sample j maps to input `x = (a*j + b) % 1024`. A majority vote over the three aligned views removes the per-view errors and leaves 28 shared ones. We then did Reed-Muller majority-logic decoding from degree 4 down to 0. For a degree-d monomial, XOR the truth table over each of the 2^(10-d) disjoint subcubes and take the majority, then strip the found terms. The decoded function differs from the majority table in exactly 28 places. The `[mask, coefficient]` list opens the final envelope.

### Traps
- Converting the PNG to RGB loses everything. Work on raw palette indices.
- The XOR Latin square model is a shortcut that fits this challenge's construction, not a rule from the JSON. The grid hash confirms it.
