# Firefly Infected Trials
category: Miscellaneous
points: 150
author: jasuskixd
file: Firefly_Infected_Trials.json
flag: BYPASS_CTF{7h3_1mp05518l3_m4ch1n3_dr34m3d}
full: writeup/Firefly_Infected_Trials_Writeup.txt

## Description
Beneath the abandoned Firefly hospital, researchers left a notebook documenting a succession of experiments involving an unfamiliar device. Some observations describe its internal behavior, while others record incomplete results from earlier trials. The notebook appears to follow a deliberate progression, with the outcome of one experiment necessary to understand another. Its final pages may reveal what the researchers discovered.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The JSON has four fields: `register` (decryption rules), `first_experiment` (the only plaintext puzzle), `sealed_experiments` (33 encrypted records) and `sealed_archive`. Each experiment's answer is the key to the next. The last experiment gives a token that opens the archive, which holds a second notebook of 19 batches with two puzzles each, then a batch 20 that is the flag. That is 71 puzzles in all, mostly Boolean circuits and small machines with a few corrupted readings. The full solver is the last code block in `writeup/Firefly_Infected_Trials_Writeup.txt` (NumPy and SciPy 1.9+).

### 1. Solve the first experiment
A circuit has 9 inputs and 17 gates. The wiring is known, the gate types (AND, OR, XOR, NAND, NOR, XNOR) are not. There are 155 trace rows of measured wire values, and 13 rows each hold exactly one wrong bit. We fixed gates left to right, packed each wire's trace into one Python integer, and pruned any choice that gave more than 13 bad rows or a second error in one row. Later gates are computed from our own outputs, not the noisy measurements.

```
errors = expected ^ observed
if errors & previous_errors == 0:
    combined_errors = errors | previous_errors
```

One sequence survives: `["OR","NOR","NOR","NOR","NAND","NAND","XNOR","NAND","OR","NOR","AND","XOR","AND","NOR","NAND","OR","OR"]`.

### 2. Decrypt the experiments
The key is the raw SHA256 digest of the previous answer as compact JSON. The stream is SHA3-256 of `key || nonce || u32be counter`. Each page carries a SHA256 digest of its plaintext.

```
key = sha256(json.dumps(prev, separators=(",",":")).encode()).digest()
stream = b"".join(sha3_256(key + nonce + struct.pack(">I", i)).digest()
                  for i in range((len(ct) + 31) // 32))
```

### 3. The 33 experiments
| Exp | Puzzle | How we solved it |
|---|---|---|
| 1 to 5 | Unknown gates, unlabeled inputs, reversible gates, faulted controller | Enumerate gate labels or wiring, match traces with the allowed error count, run reversible gates backwards |
| 6 to 9 | ROBDD, signal reliability, minimal sum of products, safety interlock | Build the reduced BDD bottom-up, sum exact probabilities (exp 7 `[63,250]`), bitmask DP cover, unit propagation SAT |
| 10 to 18 | Ternary gates, multiplexers, comparator memory, carryless bus, stable states, weighted count, delay waveform, threshold cells, parity cell | Small enumerations, GF(2) elimination for the carryless kernel, an event queue for transport delays, least squares rounded to integers (exp 18 `[249,0]`) |
| 19 to 26 | Set cover, independent set, Walsh spectrum, shift recurrence, fault propagation, permutation cycles, distinguishing sequences, toggle sensitivity | Inverse Walsh transform, test all LFSR feedback masks (exp 22 `[409,67,130]`), compose permutations (exp 24 `[1,2,253]`), BFS on state pairs |
| 27 to 32 | Probe columns, Hamming distances, latch orbit, backbone, automaton word counts, noisy majority | Simulation, model enumeration with bitwise intersection, DP counting mod p |
| 33 | Parity compatibility | The XOR constraints contradict each other, so the answer is `[]` |

Decrypting record 34 with `[]` gives the token `29f14f58e2172cf056fd421ac309230a2667ddba48e239d087505d3788d1dbbd`.

### 4. Open the archive and get the dispatch
The archive key is SHA256 of the token. The stream is HMAC-SHA256 over `nonce || u32be counter`. XOR, zlib-inflate, and the 245156-byte JSON matches SHA256 `36d5b045...d26d18df`. It stores the first key as GF(2) parity equations over eight 64-bit blocks: `parity(mask[row] & block) = bit`. Gaussian elimination solves the blocks. Join them little-endian, trim to 57 bytes, and the CRC32 matches: `DISPATCH-5046693F11014701A87C8C3F8CB592D3EEE7A8B38E13A2AA`.

### 5. The 19 batches
Each batch decrypts with `shake_256(b"IL" + u32be(batch) + prev)` then zlib. `prev` is the dispatch for batch 1, then the two previous answers joined by one newline, no trailing newline.

| Batch | Case 1 | Case 2 |
|---|---|---|
| 1 | Reversible Loom: infer the CA rule, reverse it | Unwritten Parities: GF(2) image, CRC32 |
| 2 | Parity Cathedral: Berlekamp-Welch for sum and product of two polynomials | Latent Channel: Viterbi-style DP |
| 3 | Clockwork Oracle: opcode semantics, reverse program | Predicate Machine: invert conditional updates |
| 4 | Ivory Mosaic: nonogram | Adjacent Powers: inverse permutation images |
| 5 | Twofold Inventory: meet in the middle | Coupled Placement: branch and bound |
| 6 | Sealed Cargo: bitmask DP | Halfword Machine: 16-bit opcodes, inverse run |
| 7 | Residue Chronicle: consensus channels, CRT | Packed Oracle: byte order, masks, register VM |
| 8 | Network Projection: voted permutation, outlier-tolerant fit | Fragmented Seating: constraint solve |
| 9 | Postfix Scriptorium: operator map | Cipher Cages: integer programming |
| 10 | Physical Instruction Bus: reverse program | Sheared Codebook: Hamming decode, CRC32 |
| 11 | Sparse Quadratic Instrument: F257 fit on random subsets | Weighted Syntax: interval DP parse |
| 12 | Triangular Function: invert bit by bit | Interference Spectrum: backtracking with bound |
| 13 | Mutual Preference: min-cost stable matching | Projection Calc: find 7 damaged readings |
| 14 | State Bus: inverse state map | Binary Lattice: GF(2) regression on random subsets |
| 15 | Polyform Foundry: exact cover | Ghost Instrument: consensus permutation, integer fits |
| 16 | Serial Operators: inverse affine maps | Integer Lifts: undo squared updates |
| 17 | Parity-Coupled Permutation: GF(2) | Subset Transcript: meet in the middle |
| 18 | Fracture Plane: triangulation DP | Balanced Severance: minimum cut |
| 19 | Nonlinear Parity: quadratic GF(2) fit | Rotated Bit Bus: source bit and polarity per output |

The answers to batch 19 decrypt batch 20, which is the flag.

### Traps
- Experiment 33 has no satisfying mask. The intended answer is the empty array, not an error.
- In Fragmented Seating, "before" means a is earlier than b. Its value field is not a direction flag.
- Formatting is part of the key. One extra space or a trailing newline breaks the next decryption.
