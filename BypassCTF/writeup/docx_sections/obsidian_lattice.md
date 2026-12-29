# Obsidian Lattice
category: Cryptography
points: 200
author: jasuskixd
file: Obsidian_Lattice.json
flag: BYPASS_CTF{obsidian_lattice_585116ffe1087faf5185db9c00b2f23a}
full: writeup/Obsidian Lattice.txt

## Description
The Fireflies concealed the results of a failed expedition in the records of an isolated research facility. Years later, the archive has resurfaced.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The JSON has the same layout as Ferrite Cathedral: bench rows `a, b, c, (ab+c) mod p`, two calibration and sample streams hiding degree-9 polynomials, and an archive of 55 encrypted entries. We recover a dispatch string from the streams, then walk a key chain. Entries 1 to 54 are folios with two puzzles each, and every pair of answers is the key for the next entry. Entry 55 is the flag.

### 1. Recover the dispatch
The prime that divides the most bench differences `a*b+c-d` is `p = 65539` (15 of 18 rows fit). Each stream's `tag` and `export` columns are affine maps mod `p`, found by consensus over pairs of calibration rows: stream 1 uses `28084*x + 15766` and `5787*y + 29412`, stream 2 uses `11323*x + 5544` and `57495*y + 18135`. After inverting them, error-correcting interpolation gives the sum `S` and product `Q` of the two hidden polynomials. With `D = sqrt(S^2 - 4Q)`, the polynomials are `A = (S + D)/2` and `B = (S - D)/2`. Packing the four coefficient vectors as u16be and trying all orders until the length and CRC32 fields check out gives:

```text
DISPATCH-5A8F7C43DF5FAB6B4A1B5560EFD573BBFCB4A3488276062B
```

### 2. Walk the archive
```python
key = hashlib.shake_256(b"OL" + i.to_bytes(4, "big") + previous.encode()).digest(len(ct))
folio = json.loads(zlib.decompress(bytes(a ^ b for a, b in zip(ct, key))))
```

Entry 1 uses the dispatch as `previous`. After that, `previous` is the two canonical answers joined by one LF, with no trailing LF. A wrong answer makes zlib fail on the next entry, so every step is checked.

### 3. Solve the folios
Each folio record names its puzzle type, the rules and the exact answer format. Most types are recovery under noise: fit a hidden map by consensus over the clean rows, invert it, and confirm with the CRC32 or SHA-256 the record provides. The rest are exact optimisation or search problems with fixed tie-breaking rules.

| Folio | Puzzles | How solved |
|---|---|---|
| 1 | Differential Stream, Residue Chronicle | XOR-delta frames with CRC links; affine channel fit, then CRT |
| 2 | State Bus, Network Projection | invert state output map; RANSAC fit of adjacency rows |
| 3 | Split Codeword, Adjacent Powers | error-correcting interpolation; recover one-step permutation |
| 4 | Black Pendulum, Stripe Morgue | bounded state search with sensor fit; per-column polynomial correction |
| 5 | Transposed Bitplanes, Reversible Loom | bit permutation and RLE; brute force 256 cellular rules |
| 6 | Serpentine Film, Ivory Mosaic | undo row masks and scan order; nonogram constraint search |
| 7 | Subset Transcript, Overlapping Export | meet in the middle; place rotated fragments |
| 8 | Glass Orchard, Matching Vault | LSBs at fiducial lattice points; signed axis permutation fit |
| 9 | Composite Register, Resonance Kernel | invert affine field map; fit and invert a 9-tap filter |
| 10 | State Echo, Orphan Recurrence | infer transitions; Berlekamp-Massey run backwards |
| 11 | Column Cipher, Threefold Budget | probe-derived permutation and substitution; bounded knapsack search |
| 12 | Erased Stripes, Twin Choirs | XOR parity lane rebuild; sum and product polynomial split |
| 13 | Calibration Film, Reservoir Relay | pixel nibble classifier; min-cost flow |
| 14 | Projection Calc, Unglossed Register | integer grid from projections; prefix-free word segmentation |
| 15 | Interaction Ghost, Frozen Recurrence | bounded integer model fit; recurrence fit and forecast |
| 16 | Archive of Echoes, Rational Refraction | undo whitening, RLE, XOR-delta; rational Berlekamp-Welch |
| 17 | Interference Spectrum, Binary Lattice | branch and bound colouring; GF(2) affine map inversion |
| 18 | Clockwork Oracle, Balanced Severance | recover VM opcodes and reverse program; min balanced cut |
| 19 | Congruence Matrix, Packed Oracle | modular tables with CRT; unpack fields, reuse the VM solver |
| 20 | Triangular Function, Carry Cipher | GF(2) bitwise inversion low to high; invert affine feedback |
| 21 | Prism Matrix, Composite-Ring Cipher | invert affine map with feedback; affine rows mod 65536 |
| 22 | Polyform Foundry, Perspective Survey | exact cover; homography from 4-point subsets |
| 23 | Circular Multiplication, Weighted Syntax | invert circulant matrix; interval DP over a grammar |
| 24 | Trellis Echo, Locked Circuit | 16-state Viterbi; shortest path over keys, doors, time |
| 25 | Integer Lifts, Textile Codec | reverse square-add steps; MTF and inverse BWT |
| 26 | Parity-Coupled Permutation, Twofold Inventory | cancel common parity by XOR; meet in the middle |
| 27 | Sable Grammar, Field of Mirrors | learn word order from glosses; prime and polynomial split |
| 28 | Exponent Ledger, Mosaic of Salt | discrete logs, invert exponents mod 65536; tile edge matching search |
| 29 | Signed Road Register, Unwritten Parities | integer program; GF(2) elimination |
| 30 | Phase Mesh, Hidden Dendrite | two-hop phase voting; majority-height clustering |
| 31 | Feedback Cell, Feedback Alphabet | fit state update; recover multiplier, period and IV |
| 32 | Circular Bloom, Affine Transport | read overlap graph; invert byte affine feedback |
| 33 | Lane Permutation, Nonlinear Parity | lane position and mask fit; quadratic ANF fit, 256-byte inverse |
| 34 | Sequence Alignment, Numbered Shares | edit-distance DP; degree-11 interpolation with errors |
| 35 | Ghost Instrument, Sheared Codebook | bounded sensor model; Hamming syndrome correction |
| 36 | Rotated Bit Bus, Latent Channel | bit permutation by consensus; min-cost hidden-state DP |
| 37 | Causal Order, Mixed Radix | moment-constrained assignment; mixed-radix digit permutation |
| 38 | Residue Mirror, Two Half-Rounds | quadratic roots and CRT; recover nibble tables |
| 39 | Reordered Alphabet, Sparse Quadratic Instrument | permuted Base32; sparse quadratic fit |
| 40 | Scarred Inscription, Cipher Cages | edit-repair checked by CRC; Latin grid integer program |
| 41 | Drifted Public Clocks, Mutual Preference | quadratic clock fit; stable matching at min cost |
| 42 | Postfix Scriptorium, Coupled Placement | operator mapping via CRC; quadratic assignment branch and bound |
| 43 | Extension Field Bus, Broken Telegraph | affine map over GF(256); rebuild Huffman lengths and bursts |
| 44 | Serial Operators, Projective Alphabet | invert affine ops in reverse; fractional-linear map |
| 45 | Fragmented Seating, Fracture Plane | backtracking; min-weight triangulation DP |
| 46 | Quiet Carrier, Fractional Press | despread and Hamming decode; exact arithmetic decoding |
| 47 | Root Register, Sealed Cargo | scan the whole field for roots; exact partitioning |
| 48 to 54 | repeats of earlier types | same solvers as above |

### 4. Read the flag
After folio 54, entry 55 decrypts to UTF-8 text, which is the flag.

Solver: the full `obsidian_solver.py` is at the end of `writeup/Obsidian Lattice.txt`, along with every folio's canonical answer. With `Obsidian_Lattice.json` beside it and numpy, scipy and Pillow installed, `py -3 obsidian_solver.py` reached the flag in about 24 seconds. `--resume` reuses answers saved in `.obsidian_work`.

### Traps
- The square-root sign and the stream order are not given, so the dispatch needs all fragment orders tried against the CRC.
- Answers must match the record's canonical format exactly (sorted lists, `|` separators, lexicographic tie-breaks). One character off breaks the chain.
- Seven folios at the end reuse earlier types with new data. A solver registry keyed by record name handles them for free.
