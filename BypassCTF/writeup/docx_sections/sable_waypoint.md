# Sable Waypoint
category: OSINT
points: 200
author: jasuskixd
file: Sable_Waypoint.png
flag: BYPASS_CTF{sable_waypoint_8b7d50e9025cd3bed12be7d41c92d9e6}
full: writeup/Sable_Waypoint_Writeup.txt
solver: writeup/sable_waypoint_solvers

## Description
A Firefly lookout vanished while mapping the ruins beyond Jackson. A salvaged survey is the only record of the route she took.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The 1910x1280 PNG is a survey map with a 96x96 letter atlas and six numbered 11x11 plates. Two `tEXt` chunks describe the layout and the hidden archive. Placing the plates and reading the letters under their numbered cells gives a Base32 dispatch seed. The seed opens a chain of 55 encrypted records in custom `aSTr` chunks. Records 1 to 54 each hold two puzzles, and record 55 is the flag. Solvers are in `writeup/sable_waypoint_solvers/`; `python run.py` there redoes the chain from the dispatch to the flag in about 35 seconds (needs numpy, scipy, z3-solver, pillow and node).

### 1. Read the metadata
The `field-record` chunk gives the pixel layout of the atlas and plates, 15 squared distances ("range2"), `faults = 1` and `dispatch = B32`. The `archive-record` chunk says there are 55 records in `aSTr` chunks and how they are encrypted. Each atlas cell has a terrain colour and one Base32 letter.

### 2. Place the plates
`plates_match.py` compares each plate with the atlas in all eight rotations and reflections. Each plate fits at three places, with 118 of 121 cells agreeing. `plates_ranges.py` tries all 3^6 combinations against the 15 distances. One combination satisfies 14 of 15 and the next best only 11. The false reading is A-F (05233).

| Plate | A | B | C | D | E | F |
|---|---|---|---|---|---|---|
| Top-left row,col | 72,58 | 16,16 | 2,58 | 58,2 | 2,16 | 2,44 |

### 3. Decode the dispatch
`dispatch.py` reads the atlas letter under each numbered cell, in number order, plates A to F. A and B have 16 numbered cells and C to F have 15, so there are 92 letters. Pad and Base32-decode:

```
DISPATCH-5F3100691AD21B69D9C9035F8BB05A2953848C23088A9C43
```

### Record key schedule
```
stream_n = SHAKE256(b"SW" || u32be(n) || previous)
record_n = zlib.decompress(ciphertext XOR stream_n)
```

`previous` is the dispatch for record 1, then the previous record's two answers joined by `\n` (`drv.py`). A wrong answer gives a zlib error, and many puzzles also carry a SHA-256 or CRC32 of their answer.

### 4. Solve the records
Each record is an HTML page with two puzzles. The solver for record n is `sN.py`.

| Records | Puzzle types | How solved |
|---|---|---|
| 1 to 10 | Cage Latin square, noisy polynomial mod 257, drifting clocks, 4-colouring, residues with CRT, dual-tone and stereo audio, prefix code, Reed-Solomon stripes, subset sum, Moebius map, Viterbi, Mealy machine, invented glosses | z3, meet in the middle, codebooks learned from examples |
| 11 to 25 | Min-cost flow, nonogram with erased runs, triangulation, genome assembly, homography, sequence alignment, payment ledger, star plates, LSB plates with decoy fiducials, 11-site assignment, pendulum brute force, scheduling, 3-D rays | Exact search and DP, majority fit to reject decoys |
| 26 to 47 | Polynomial shares, phase mesh with 260 bad edges, stable matching, Hamming(7,4), job shop, CRT with 5 bad channels, arithmetic coding, GF(2) parities, mural, graph cut, coupled sensors, permuted base32, discrete logs, mixed radix, mazes | Same toolkit; for coupled sensors the genuine model is the minority |
| 48 to 54 | Repeats of earlier types with new data | Reused the earlier solvers |
| 55 | Plaintext | The flag |

### Traps
- The dispatch is a seed, not the flag.
- In record 39 the coupled-sensor data has a consistent fake model with more rows than the real one, so majority voting fails.
