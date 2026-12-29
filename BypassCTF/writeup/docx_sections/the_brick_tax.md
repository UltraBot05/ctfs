# The Brick Tax
category: Steganography
points: 150
author: jasuskixd
file: The_Brick_Tax.png
flag: BYPASS_CTF{0n3_p3bbl3_07h3r_w4y_70_v1c70ry}
full: writeup/teammate/The Brick Tax.txt

## Description
A battered Firefly meme survived two faulty print passes in an abandoned supply depot. Only two registration marks survived the transfer. The group insists a single brick can solve every problem, but this copy preserves a meticulous wall survey.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The 2118x2118 RGB image hides two "print passes" as small colour differences, constant over 6x6 blocks. Each pass alone is random. Aligned with the help of registration marks and XORed, they show a survey panel and a 10x10 wall of coded bricks. Reassembling the wall gives a receipt that describes a domino optimisation, whose answer opens a record with a binary optimisation, whose answer opens the flag. Our solver is `writeup/The Brick Tax.txt`, a runnable Python script (Pillow, numpy, scipy 1.9 or newer); `--survey` prints the hidden panel as ASCII.

### 1. Extract the two passes
Each 6x6 block is one cell of a 353x353 grid, and all 36 pixels agree, so the first pixel is enough:

```
first  = ((g - r) // 2)[::6, ::6]
second = ((g - b) // 2)[::6, ::6]
```

Load the channels as `int16`, since with uint8 the negative marks wrap. Both planes hold 2-bit symbols 0 to 3. Each plane also has two out-of-range cells, -1 and -2. These are the registration marks.

### 2. Align and XOR
The second pass is an affine wrap of the first, modulo 353. In the first plane both marks sit on the same row, so their separation gives the horizontal step vector of the second grid, (238,266). We found the vertical step by scoring every candidate against the blank row just below the marks, where a correct match XORs to zero. The winner was (19,303). XORing the first plane with the aligned second plane shows a text panel in rows 0 to 65 and the wall below it (x 56 to 295, y 72 to 311).

### 3. Read the survey rules
The panel says: 10x10 stones of 24x24, each with a local ink permutation and a dihedral rotation. Inset corners clockwise from top-left are inks 3,2,1,0. Each edge has 15 dots at offsets 4 to 18, encoded as Hamming(15,11) with even parity, LSB first, with up to 2 damaged bits. The seam index points into the codebook `0,3,5,6,8,11,13,14,17`. Outer edges are 0 and inner seams must match. The 16x16 core at (4,4) is read as quads MSB first: a u16 serial, four u16 big-endian costs, then a slice of the receipt. In wall order, the first u16 is the receipt length.

### 4. Rebuild the wall
For each brick we tried the eight orientations, kept the one whose corners relabel correctly, and listed every codebook seam within two bit errors on each edge. Choosing only the nearest codeword can lose ties, and 27 edges stayed ambiguous. A backtracking search places bricks so that seams match. Several layouts look identical at the edges, so we accepted the one whose serials hash to the receipt's `wall_sha256`. The joined cores give a 3435-byte JSON receipt.

### 5. Solve the domino tiling
The receipt asks for a cover of the 10x10 wall with 50 dominoes, 24 of them vertical, at minimum total cost, with a "tax" residue of 7 mod 11 and a "stamp" residue of 3 mod 7. Costs, taxes and stamps come from the brick costs, serials and seam labels. A memoised dynamic program gives a lower bound on the cost of finishing any partial cover. Depth-first search then explores only placements that can still reach the printed minimum, 340037.

### 6. Choose the facings
The domino list, in first-uncovered-cell order with each entry `[r, c, "R" or "D", first serial, second serial, seam]`, is the key material as compact JSON (key SHA-256 of the material, keystream HMAC-SHA256 over a 4-byte big-endian counter, plaintext SHA-256 checked). The opened record must be zlib-decompressed before it parses as JSON. It asks for one facing bit per support: exactly 25 ones, a weighted sum of 7 mod 17, and minimum total weight of observations `(i, j, parity, weight)` where `bits[i] ^ bits[j]` disagrees with the parity. We modelled each XOR with four linear inequalities and solved it as a MILP with `scipy.optimize.milp`. The disagreement weight was 125. The bit array opens the last record, which is the flag.

### Traps
- Each pass alone looks like noise. Only the XOR of the aligned passes carries data.
- Taking the nearest codeword per edge can pick the wrong seam. Keep every codeword within distance 2 and let the wall search decide.
- Edge matching alone allows more than one wall. The serial checksum picks the right one.
