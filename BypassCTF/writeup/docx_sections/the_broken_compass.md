# The Broken Compass
category: Cryptography
points: 150
author: 4N5H-007
file: The_Broken_Compass.html
flag: BYPASS_CTF{IT_WAS_TURNING_GRILLE_CIPHER_007}
full: writeup/The_Broken_Compass.txt

## Description
Beyond the quarantine zone, a missing survivor left behind three intercepted transmissions, a shattered stencil, and two compasses that disagree.

His journal is all that remains. Somewhere between the damaged fragments and the distorted signals lies his final message.

Not every direction leads to the truth.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The HTML page is a workbench with a journal, two compass dials, a 20x20 stencil board with 7 jigsaw pieces, and a reader for three 20x20 letter grids. It is a turning (Fleissner) grille: the stencil is laid on a grid, the letters under the holes are read, and the stencil is turned a quarter at a time until every cell has been read once. All the data is in `<script id="puzzle-data">`, so we parsed that JSON in Python and did not run the page.

### 1. Parse the data
`pieces` holds 7 rectangles. Each cell has a state (`O` open hole, `X` metal, `?` scar) and four edge labels `[n,e,s,w]`. `grids` holds the three ciphertexts EMBER, QUARRY and CACHE. In the grids, `·` means a space and `#` ends the message.

### 2. Solve the jigsaw
The piece areas (48, 36, 36, 54, 104, 66, 56) add up to 400, which fills the board exactly. The journal gives three rules: edges labelled `F` face the outer frame, touching edges carry the same die mark (P8, R4, V9, K7, T5, D3, M6, Q2), and the copper rivet (`mark: true`) sits at the upper-left. A backtracking search places a piece in all four rotations at the first empty cell and finds a unique edge-matched tiling.

The tiling is also valid when the whole sheet is rotated 180 degrees. Our search found that twin, with the rivet at (19,19), so we rotated the stencil 180 degrees to put the rivet at (0,0).

### 3. Rule: one hole per family of four
`(r,c) -> (c,19-r) -> (19-r,19-c) -> (19-c,r)`

The journal says the sheet "must breathe exactly once" over four turns, and that the rust ate 25 squares but never twice in one family. So each family of four rotation-linked cells has exactly one hole. If a family already has an `O`, its scars are metal. If it has none, its single scar is the hole. This gives exactly 100 holes.

### 4. Read a burst
For each rotation k in the dial's order, we collected the grid cells visible through the rotated holes, walked them in the chosen scan order, and concatenated the four turns. The dials use N=0, E=1, S=2, W=3. Dial I (WREN) points east and curls clockwise, giving `[1,2,3,0]`. Dial II (MOTH) points west and curls counterclockwise, giving `[3,2,1,0]`.

### 5. Follow the chain
| Burst | Rotations | Scan | What it says |
|---|---|---|---|
| EMBER | [1,2,3,0] | row snake from NW | `CHECK/EMBER-27/` handshake, so Dial I is the true dial. Next leaf starts two quarters clockwise, columns from the east wall, alternating up and down |
| QUARRY | [3,0,1,2] | column snake from SE | Next leaf starts one quarter counterclockwise with the sense reversed, perimeter spiral inward from NW. Join four labelled strips in N, E, S, W order with underscores |
| CACHE | [2,1,0,3] | spiral from NW | NORTH=IT_WAS, EAST=TURNING_GRILLE, SOUTH=CIPHER, WEST=007, plus decoys GATE, RADIO, TUNNEL |

Dial II gives scrambled text on EMBER. Joining NORTH, EAST, SOUTH and WEST with underscores and wrapping the result in `BYPASS_CTF{}` gives the flag.

```python
print(read_burst(2, [2,1,0,3], 'spiral-nw').split('#')[0])
```

Solver: the Python in `writeup/The_Broken_Compass.txt` (standard library only) covers the jigsaw search, the scar repair and the burst reader.

### Traps
- The 180-degree twin tiling passes every edge check. Only the rivet shows the right orientation.
- CACHE lists three false supply IDs (GATE, RADIO, TUNNEL). Only the four compass strips go in the flag.
