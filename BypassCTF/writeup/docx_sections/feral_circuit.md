# Feral Circuit
category: Hardware
points: 200
author: jasuskixd
file: Feral_Circuit.vcd
flag: BYPASS_CTF{feral_circuit_73fbfc602356d5cc79253748c5511ec1}
full: writeup/Feral_Circuit_Writeup.txt

## Description
A salvaged electronic recorder captured the final moments of an underground laboratory. Its last activity remains unexplained.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The VCD records five signals: `CLK` (A), `MODE` (B), `REF` (C), `BUS` (D) and a 256-bit `ARCHIVE` word (E). A `CONTROL` comment in the header describes the storage and the encryption. Calibration samples give a bit permutation that decodes a dispatch string. That string keys the first of 55 encrypted records, and each record holds two puzzles whose answers key the next record. The last record is the flag.

### 1. Sample on the clock
Record the signal values on each rising clock edge (`1A`). The mode decides what the sample means.

| Mode | Content | Samples |
|---|---|---|
| 0 | Known REF and BUS byte pairs (calibration) | 80 |
| 1 | Encoded dispatch bytes on BUS | 57 |
| 2 | Encrypted archive, 32 bytes per sample | 49,245 |

### 2. Recover the bus mapping
Each BUS bit is one REF bit, possibly inverted. Eleven calibration bits are deliberately wrong, so a strict match fails. For each BUS bit we tried all eight REF bits and both polarities and kept the one with the fewest mismatches. The total is exactly 11 errors.

| BUS bit | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| REF bit | 0 | 3 | 5 | 6 | 2 | 1 | 7 | 4 |
| XOR | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 0 |

Inverting this on the 57 mode-1 bytes gives `DISPATCH-A0E25A9E8A60280987624EA7041BD051F20C1DBC90B6F84E`. Its CRC32 is 1085955926, the value in the `CONTROL` comment.

### 3. Split the archive
Convert each mode-2 value to exactly 32 big-endian bytes (VCD drops leading zeros), join them and keep the first 1,575,824 bytes as the header specifies. The archive is a sequence of `[4-byte big-endian length][ciphertext]` records, 55 in total.

### Record decryption
```
keystream = SHAKE256(b"FC" + seq.to_bytes(4, "big") + previous)
plaintext = zlib.decompress(ciphertext XOR keystream[:len(ciphertext)])
```

This is the rule from the `CONTROL` comment. `seq` starts at 1. For record 1, `previous` is the dispatch string. For record n+1, it is the two answers of record n joined by one `\n` with no trailing newline. A wrong answer makes the next record fail to decompress, which works as an answer checker.

### 4. Solve the puzzle chain
Records 1 to 54 decompress to an `FWR3` container with `SPEC` (text instructions) and `DATA` (JSON input) sections, each with a 4-byte big-endian length. Every record has two puzzles, 108 in total. We read each SPEC, solved both puzzles with a small script, formatted the answers exactly as specified and moved on. A few examples:

| Puzzle | How we solved it |
|---|---|
| Integer Lifts (record 38) | Undo `cells[i] += c * cells[j]**2` in reverse order |
| Parity Cathedral (43, 54) | Fit S = f + g while rejecting bad pairs, interpolate P = f * g, take the square root of S^2 - 4P to get f - g |
| Causal Order (54) | Backtrack over topological orders with group sum pruning, check CRC32 for each candidate |
| Coupled Placement | Branch-and-bound minimisation |
| Frozen Recurrence, Resonance Kernel | Modular linear equations with outlier rejection |
| Packed Oracle, Halfword Machine | Recover the instruction encoding and reverse the VM |
| Ivory Mosaic | Nonogram line candidates and propagation |
| Twofold Inventory | Meet-in-the-middle subset search |
| Trellis Echo | Viterbi decoding plus CRC32 |
| Nonlinear Parity | Gaussian elimination over GF(2) with outlier rejection |
| Blackout Timetable | Resource-constrained shortest path |
| Ghost Instrument | RANSAC to find the real model among decoys |

### 5. Reproduce
`solve_feral.py` parses the VCD, checks the dispatch CRC and decrypts all 55 records using our verified checkpoint of the 108 answers. `--dump records` writes every SPEC and DATA section to disk for anyone who wants to re-solve a puzzle. Record 55 decrypts straight to the flag text.

### Traps
- In Causal Order, the first order that satisfied the group sums was wrong. We had to check the CRC32 of every candidate before stopping.
- Answer formatting must match the SPEC exactly. A trailing newline or a different sort order breaks the next record.
