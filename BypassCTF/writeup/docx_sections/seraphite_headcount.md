# Seraphite Headcount
category: Miscellaneous
points: 100
author: jasuskixd
file: Seraphite_Headcount.csv
flag: BYPASS_CTF{n0_0n3_15_ju57_4_num83r}
full: writeup/Seraphite_Headcount_Writeup.txt

## Description
A fragmented Seraphite settlement register lists its residents in unusual arrangements. The missing names and positions were recorded indirectly through witness observations and comparisons between groups. Each surviving entry captures only part of the truth, but the full record might still be recovered from the combined evidence.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The CSV has columns `kind,index,data`. Row kinds are `control` (how to make the first token), `census` (three small logic puzzles), `notebook` (the decryption scheme and a salt), `page` (the SHA256 of each decrypted page) and `body` (Base64 ciphertext). The three census answers give the key to page 1. Each of the 21 pages is a puzzle whose exact answer string decrypts the next page, and page 21 is the flag. The full solver is in `writeup/Seraphite_Headcount_Writeup.txt` (functions `n1()` to `n20()`).

### 1. Solve the census
- Bunkroom: a 5x5 Latin square with pair-sum clues `[r1,c1,r2,c2,sum]`. Try each value for the top-left cell and propagate by subtraction. One grid survives: `24153 / 35214 / 13542 / 41325 / 52431`.
- Procession: 8 residents with clues `[a,b,d]` meaning b stands d places after a. Brute force over 8! orders gives `5,1,2,3,4,0,6,7`.
- Witnesses: 13 bits with group counts. Brute force over 2^13 gives `1,0,1,0,1,1,0,1,0,1,0,1,0`.

### 2. Make the census token
The control row says to put the three answers in a JSON array in census order, serialise it with no whitespace and take SHA256.

```
data = json.dumps(answers, separators=(",", ":"), ensure_ascii=True)
token = hashlib.sha256(data.encode("ascii")).hexdigest()
# 09515f1c3c5aa28218aafb219a984771dfd48db47aefb7c889b13182fbaa50fe
```

### 3. Decrypt a page
The notebook salt is `e77860de5111154fa2db7f6cdd0f17b4`. For page n, the key is SHA256 of the previous answer (UTF-8) followed by the salt bytes. The keystream is HMAC-SHA256 blocks over the page number (2 bytes) and a counter (4 bytes), both big-endian. XOR with the Base64 body, zlib-inflate, then compare with the stored SHA256.

```
key = sha256(prev.encode() + salt).digest()
blk = hmac.digest(key, struct.pack(">HI", n, ctr), "sha256")
```

For page 1 the previous answer is the census token. After that it is the raw answer string of the previous puzzle, not its hash.

### 4. Solve the 20 pages
| Page | Puzzle | How we solved it |
|---|---|---|
| 1 | Telescope plate | Fit rotation, scale, shift and reflection from fiducial pairs, nearest-neighbour match the 42 real stars |
| 2 | Damaged nonogram | Enumerate row and column patterns, prune, check quadrant and diagonal counts |
| 3 | 8x8 cage puzzle | Binary variables per digit, SciPy MILP |
| 4 | Polyform tiling | Exact cover with anchored pieces |
| 5 | 3D beacon | Signed axis permutations and voted offsets per frame, then squared-range equations |
| 6 | Inventory | Meet in the middle on mass and flux |
| 7 | Transit network | Brute-force gate period, phase and span, then DP route (toll 161, tick 32, voucher `Q066`) |
| 8 | Detector image | Parity clues as XOR equations, Gaussian elimination over GF(2), CRC32 check |
| 9 | Network rebuild | Voted label permutation, least squares on random subsets per channel |
| 10 | Byte S-box | Quadratic Boolean functions fitted over GF(2) on random subsets, then invert |
| 11 | Graph partition | Enumerate sets of 11 with vertex 0, quota filter, minimum cut 1214 |
| 12 | Point clouds | 48 signed axis permutations, most common translation hits 21 points |
| 13 | Stable matching | Enumerate matchings, drop blocking pairs, minimum cost 2087 |
| 14 | Inspection route | Bitmask DP with precedence, cost 555 |
| 15 | Channel assignment | Backtracking with a cost lower bound, cost 867 |
| 16 | Weighted subset | Meet in the middle on count, sum and cube sum |
| 17 | 2D beacon | Same method as page 5 in two dimensions |
| 18 | Clustering | Voted pairwise distances, merge by ultrametric height |
| 19 | Min-cost flow | Linear programming with integral check, cost 154073059 |
| 20 | Street offsets | Randomised propagation until exactly 6 constraints disagree, SHA256 check |

Page 21 decrypts with the page 20 answer and passes its SHA256 check.

### Traps
- The answer formats are strict. Case, order, separators and whitespace all change the key, so follow each page's format line exactly.
- Several pages contain deliberately corrupted readings (pages 5, 9, 10, 17, 20). Use voting or random-subset fitting instead of a plain solve.
