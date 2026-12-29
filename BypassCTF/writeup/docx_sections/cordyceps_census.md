# Cordyceps Census
category: Miscellaneous
points: 200
author: jasuskixd
file: Cordyceps_Census.csv
flag: BYPASS_CTF{cordyceps_census_d2cb6be32e9057854b43abc5ade69799}
full: writeup/teammate/Cordyceps_Census.txt

## Description
A handwritten quarantine register was transcribed shortly before its keeper disappeared. The final entries point to an account that was deliberately buried.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The CSV (columns `type,index,value`) is an outer sudoku that unlocks a chain of 55 encrypted records. Records 1 to 54 each hold two puzzles, 108 in total of 94 different kinds. Each record's answers are the key to the next record, and record 55 is the flag in plain text. Our write-up `writeup/teammate/Cordyceps_Census.txt` is also a Python script: put it next to the CSV and run `python Cordyceps_Census.txt` (needs NumPy and SciPy, about 20 seconds). It recomputes every answer from the CSV, and `--answers` prints them.

### 1. Read the row types
- `control`: one JSON note with the rules and the key domain string.
- `grid`: nine rows of nine digits, 0 for blank. This is a sudoku.
- `glyph`: 57 entries `[row, column, nine symbols]`.
- `archive`: 185 Base64 pieces indexed `record:part:total`.

### 2. Solve the sudoku and read the dispatch
The sudoku has exactly one solution. A plain backtracker that branches on the cell with the fewest options is enough. Then, for each glyph in index order, take the solved digit d in its cell and pick symbol number d of its nine symbols. The 57 symbols spell a string that starts `DISPATCH-`. That string is the key for record 1.

```
prev = "".join(s[S[r][c]-1] for r, c, s in glyphs)
```

### 3. Open the records
Sort each record's pieces by part number, join and Base64-decode them to get 55 blocks. The control row gives the stream:

```
ks = shake_256(b"CC" + struct.pack(">I", seq) + prev.encode()).digest(len(c))
m  = zlib.decompress(bytes(x ^ y for x, y in zip(c, ks)))
```

For record 1, `prev` is the dispatch. After that it is the previous record's answers, in printed order, joined by newlines. A wrong answer makes the next record fail to inflate, so every answer is checked for free. Each opened record is itself a CSV with columns `record,name,specification,observations`.

### 4. Solve the 108 puzzles
We wrote one function per puzzle kind, registered by its name with `@solver("...")`. Most puzzles hide a few deliberately false readings, so the recurring methods are ones that tolerate bad data.

| Method | Used for (examples) |
|---|---|
| Berlekamp-Welch over GF(p) | Numbered Shares, Split Codeword: polynomials and rational functions with false points |
| RANSAC over Z and GF(p) | Interaction Ghost, Composite Register, Circular Multiplication: linear models with a known number of bad rows |
| Gaussian elimination over GF(2) | Unwritten Parities: parity clues for a bit image, CRC32 picks among free variables |
| Majority vote | Lane Permutation (XOR masks), Anonymous Scans (coordinate frames), Drift Register (device calibration) |
| Dynamic programming | Sequence Alignment, Single-Pass Itinerary, Sealed Cargo: alignment, routes, packing |
| Dijkstra and search | Blackout Timetable, Clockwork Labyrinth, Violet Transit, Polyform Foundry, Ivory Mosaic: timetables, mazes, tilings, nonograms |
| Exhaustive enumeration | Balanced Severance: every quota-compatible balanced cut |
| Meet in the middle | subset-sum style inventories |
| L1 linear programming | sparse false readings |
| FFT and tone correlation | the audio puzzles |
| CRC32 or SHA256 | picking the right candidate when a record supplies a checksum |

Where a record gives an `answer_sha256` or a CRC32, the solver generates candidates and keeps the one that matches.

### Traps
- Answer formats are exact. Ordering, separators and coordinate conventions (for example `x.y` sorted by row, then column, in Polyform Foundry) all go into the key.
- The puzzle kinds repeat with different data, so one correct function per kind covers every occurrence. Writing them generally saved time on later records.
