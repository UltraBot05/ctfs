# WLF Roll Call
category: Forensics
points: 150
author:
file: WLF_Roll_Call.csv
flag: BYPASS_CTF{3v3ry_m1551n9_f4c3_m4773r3d}

## Description
The handout was a single CSV file, `WLF_Roll_Call.csv`, holding a chain of encrypted puzzle pages and archive rows.

## Solution
### Overview
The CSV is a chain of locked boxes where each answer is the key to the next. Layer 1 is 35 chained puzzle pages that end in a token. The token decrypts a hidden archive, which is a second CSV. A Sudoku in that CSV gives a `DISPATCH-...` key, and the dispatch opens 19 record sets: sets 1 to 18 hold two puzzles each and set 19 is the flag. The CSV is not kept on disk, so this section follows our write-up. Our teammate's `solve.py` (not in the repo) starts from the layer 1 token and needs numpy, scipy, networkx, rapidfuzz, z3-solver and python-sat. It caches solved sets, so it can be stopped and resumed.

### 1. Layer 1 pages
Page 1 is plain text. Pages 2 to 36 are encrypted, each keyed by the previous answer:

```
key    = sha256(previous answer as compact JSON)
stream = BLAKE2b(nonce + u32(counter), key=key, digest_size=32)
plain  = ciphertext XOR stream
```

The last page gives the token `f100ed2f81cdd4ee66b0ff44fa386ae2e4d5b94ae5de6074bc848ed94c0e2ba3`. The solvers for these 35 pages are not in `solve.py`.

### 2. Open the hidden archive
Join the `archive_data` rows in order and base64-decode them.

```
key   = sha256(token)
ks    = HMAC-SHA256(key, nonce + u32(counter))
csv2  = zlib.decompress(data XOR ks)
```

### 3. The dispatch
The second CSV has a Sudoku and rows of glyphs. Solve the Sudoku and use the solved digits to pick letters from the glyph rows. That gives:

```
DISPATCH-401A2A1E84018525306FDEF2CA79570BDF68DC09BB695500
```

### 4. Unlock the 19 record sets
For set N, join its archive pieces, base64-decode, then:

```
ks  = shake_256(b"WC" + u32(N) + previous).digest(len(ct))
set = zlib.decompress(ct XOR ks)
```

For set 1, `previous` is the dispatch. After that it is the answers of the previous set joined by a newline. A wrong answer makes the next set fail to open.

### 5. The 36 puzzles
| Set | Puzzles |
|---|---|
| 1 | hidden input of a machine; repair damaged strings |
| 2 | pack cargo boxes; 8x8 sum-cage grid |
| 3 | seating order; cheapest route |
| 4 | find a walker on a map; gate timetables and route |
| 5 | pick items matching totals; match aliases |
| 6 | colour a graph cheaply; split a graph in two |
| 7 | schedule factory jobs; match two record lists |
| 8 | nonogram; 49-piece picture jigsaw |
| 9 | fix payment accounts; knapsack |
| 10 | crack a symbol code; correct drifting clocks |
| 11 | match star photos; decode a made-up language |
| 12 | stable matching; order events |
| 13 | maze with keys and switches; crew scheduling |
| 14 | rebuild a tree; find a beacon |
| 15 | reverse a shuffle; match landmarks |
| 16 | cheapest pipe flow; place instruments |
| 17 | fit shapes on a board; cheapest parse tree |
| 18 | find a 3-D beacon; align two sequences |
| 19 | the flag |

Set 19 decrypts to the flag.
