# Emergency interlock
category: Reverse Engineering
points: 100
author: jasuskixd
file: Emergency_Interlock.vcd
flag: BYPASS_CTF{0n3_m0r3_h34r78347}
full: writeup/Emergency_Interlock_Writeup.txt

## Description
A portable recorder found in the hospital basement captured the final activity of a safety interlock. The electrical lines were rewired after a fault, and some of the readings are incomplete. Patterns in the observed signals suggest the circuit was trying to preserve a message before it failed.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The VCD is a logic analyser dump with six signals (clk, valid, reset, cal, module, line) and two comment blocks. `CONTROL4` is JSON describing the line protocol, and `NOTES4` is base64 JSON with 21 sealed records. Decoding the line in each of 10 modules gives a hex token. The token opens record 1, records 1 to 20 are puzzles whose answers open the next record, and record 21 is the flag.

Our write-up file `Emergency_Interlock.txt` is also the solver. Run `python Emergency_Interlock.txt` beside the VCD. Every value is recomputed from the file. numpy is only needed for the audio puzzle in note 19.

### 1. Decode the waveform
For each of the 10 modules, sample only on that module's clock edge (rising or falling, from `CONTROL4`). `reset=1` starts a new word and gives the line's starting level. `valid=1` with `reset=0` gives one line sample, 9 per word: 8 data bits and an even parity bit.

The bits are differential: a toggle of the line means either 0 or 1, and which one is unknown per module. The bit order (LSB or MSB first) is also unknown per module. We tried all four conventions and kept the one where every word has good parity and the calibration words decode to `150, 59, 208`. The 9 data bytes from each of the 10 modules, written as hex, form the token.

### Record key
```
key       = SHA256(previous_answer || salt)
keystream = HMAC-SHA256(key, u16be(n) || u32be(counter)), counter 0, 1, ...
plaintext = zlib_inflate(base64(body) XOR keystream)
```

Record 1 uses the token. Each record carries the SHA-256 of its plaintext, so a wrong answer fails either zlib or the hash check.

### 2. Solve the 20 notes
| Note | Puzzle | Method |
|---|---|---|
| 1 | Affine sensors, mixed models | Permutation search plus RANSAC, sensor B picks the real model |
| 2 | Maze with keys, doors and switches | Dijkstra over (position, keys, doors, switches, t mod 5) |
| 3 | Damaged canonical Huffman | Brute-force missing lengths and burst positions, check CRC32 |
| 4 | VM with unknown opcodes | Try opcode maps, derive the export bus, run backwards |
| 5 | Mealy machine | Constraint propagation, second outputs not trusted |
| 6 | FIR filter on a rotated ring | RANSAC kernel, try rotations, check CRC32 |
| 7 | Reversible cellular automaton | Brute-force rule and rotation, rewind |
| 8 | Packed VM | Recover field order and masks, then reuse note 4 |
| 9 | 6x6 tomography | RANSAC linear solve with trusted totals |
| 10 | Parity card | GF(2) Gaussian elimination |
| 11 | Quadratic S-box | GF(2) RANSAC per output bit |
| 12 | Rational function mod p | RANSAC linear solve |
| 13 | `a*cell[j] + b` updates | Fit each label by majority vote, rewind |
| 14 | Bit permutation plus parity | Pairwise XOR matching, then GF(2) solve |
| 15 | Scrambled instruction slots | Majority masks, try opcode maps, rewind |
| 16 | Polynomial over F257 | RANSAC linear solve |
| 17 | 6-channel affine chain mod 31 | Label permutation, RANSAC matrix, unchain |
| 18 | Order-11 linear recurrence | RANSAC on the first value after the seed |
| 19 | Dual-tone audio | Tone codebook from training audio, fit timing, CRC32 |
| 20 | Affine maps mod 65537 | Fit by majority vote, rewind |

Most notes follow one pattern: fit an unknown map from noisy examples while rejecting the stated number of bad rows, then apply its inverse to the target. The solver tries each candidate answer against the next record and keeps the one that decrypts.

### Traps
- The line coding convention differs between modules. One fixed convention for all ten gives a wrong token.
- Note 7 has several equivalent orientation conventions (rule mirroring and rotation direction). Our solver returns all of them and lets the next record's SHA-256 pick the right one.
