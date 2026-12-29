# Ferrite Cathedral
category: Cryptography
points: 250
author: jasuskixd
file: Ferrite_Cathedral.json
flag: BYPASS_CTF{ferrite_cathedral_37dce52831380bc71f42511bdab8c12c}
full: writeup/Ferrite_Cathedral_Writeup.txt
solver: chall/Cryptography/Ferrite Cathedral/Ferrite_Cathedral_Solver.zip

## Description
The handout is one JSON file, `Ferrite_Cathedral.json`, presented as a sealed transcript from a Firefly experiment beneath an abandoned hospital.

## Solution
### Overview
The JSON holds bench measurements, two calibration and sample streams, and an archive of 61 encrypted entries. Each entry is zlib data XORed with a SHAKE256 keystream seeded by the answer to the previous entry. We first recover a starting "dispatch" string from the bench and streams. That unlocks folio 1, its two puzzle answers unlock folio 2, and so on through 60 folios (120 puzzles). Entry 61 is the flag in plain text.

### 1. Find the prime
The bench rows are `a, b, c, (a*b+c) mod p`, so `a*b+c-d` is a multiple of `p` for every honest row. A few rows are false, so the GCD of all differences is 1. We took pairwise GCDs, factored them and kept the prime that divides the most differences and is larger than every field value: `p = 65539`, with 15 of 18 rows valid.

```python
print(sum((a*b+c-d) % 65539 == 0 for a, b, c, d in data["bench"]))   # 15
```

### 2. Undo the calibration
Stream rows are `x, tag, y, export`, where `tag` and `export` are affine maps mod `p`. Solving for the two constants from pairs of calibration rows and keeping the map that agrees with the most rows tolerates the bad rows.

| Stream | Tag | Export |
|---|---|---|
| 1 | 6219*x + 27104 | 11*y + 27789 |
| 2 | 54048*x + 16358 | 60153*y + 41719 |

Invert with `x = (out - b) * pow(a, -1, p) % p`. Each sample then gives an input `x`, a sum and a product.

### 3. Separate the hidden polynomials
Each stream hides two degree-9 polynomials `A` and `B`. The samples give `S = A + B` (degree 9) and `T = A*B` (degree 18), with seven bad pairs per stream. Berlekamp-Welch recovers `S` and `T` despite the errors. It adds an error-locator `E` that is zero at each bad point and solves `Q(x_i) = y_i * E(x_i)` as a linear system, then `F = Q / E`.

### Splitting a sum and a product
`D^2 = S^2 - 4T = (A - B)^2`, then `A = (S + D)/2` and `B = (S - D)/2`.

We got `D` by factoring `S^2 - 4T` over the field and halving each factor's multiplicity.

### 4. Pack into the dispatch
The packing field says `u16be coefficients; u16be length, data, crc32be, padding`. Writing each polynomial's coefficients from the constant term up as 2-byte big-endian values gives four 20-byte fragments. One starts `0039 44495350...`, a length of 57 followed by "DISP". Trying the 24 fragment orders and checking the CRC32 after the message gives:

```text
DISPATCH-25D0FD8734BF3B6409507403047B838CF947AA98237AC0F2
```

### 5. Unlock the archive
The archive control data gives the keystream format:

```python
seed = b"FC" + seq.to_bytes(4, "big") + previous.encode()
stream = hashlib.shake_256(seed).digest(len(ct))
folio = zlib.decompress(bytes(a ^ b for a, b in zip(ct, stream)))
```

Sequence 1 uses the dispatch. After that, `previous = answer1 + "\n" + answer2` with no trailing newline. A wrong answer breaks zlib decompression, so each step checks itself.

### 6. Solve the folios
Each folio is JSON with two records, each with a rule, observations and an exact answer format. Most are recovery under noise (fit a hidden map by consensus, invert it, confirm with the given CRC32 or SHA-256), the rest are exact search or optimisation with fixed tie-breaks.

| Folio | Puzzles | How solved |
|---|---|---|
| 1 | Rational Refraction, Circular Multiplication | rational Berlekamp-Welch (deg 5 over deg 4, 12 bad); kernel from probes, invert circulant over F257 |
| 2 | Field of Mirrors, Fractional Press | find prime and tag map, split sum and product polynomials; exact arithmetic decoding |
| 3 | Clockwork Oracle, Interference Spectrum | recover VM opcodes and reverse program; branch and bound colouring |
| 4 | Unwritten Parities, Affine Transport | GF(2) elimination; invert byte affine feedback |
| 5 | Stripe Morgue, Coupled Placement | per-column polynomial correction over GF(257); quadratic assignment branch and bound |
| 6 | Reversible Loom, Serial Operators | recover cellular rule and reverse; invert affine ops in reverse |
| 7 | Residue Mirror, Unglossed Register | quadratic roots picked by tags, CRT; prefix-free word segmentation |
| 8 | Feedback Alphabet, Reordered Alphabet | recover multiplier, key period, IV; permuted Base32 |
| 9 | Carry Cipher, State Echo | invert affine feedback; infer state transitions |
| 10 | Serpentine Film, Two Half-Rounds | undo row masks and scan order; recover nibble tables |
| 11 | Lane Permutation, Numbered Shares | lane position and mask fit; interpolation with errors |
| 12 | Resonance Kernel, Quiet Carrier | fit and invert FIR filter; despread and Hamming decode |
| 13 | Differential Stream, Erased Stripes | XOR-delta frames with CRC links; XOR parity lane rebuild |
| 14 | Split Codeword, Nonlinear Parity | error-correcting interpolation; quadratic ANF fit |
| 15 | Feedback Cell, Adjacent Powers | fit state update; recover permutation from probes |
| 16 | Integer Lifts, Trellis Echo | reverse square-add steps; Viterbi with CRC check |
| 17 | Column Cipher, Locked Circuit | permutation and substitution from probes; shortest path over keys, doors, time |
| 18 | Phase Mesh, Subset Transcript | phase voting via the anchor; meet in the middle |
| 19 | Exponent Ledger, Transposed Bitplanes | discrete logs, invert exponents mod 65536; bit permutation and RLE |
| 20 | Scarred Inscription, Broken Telegraph | edit repair checked by CRC; rebuild Huffman lengths and bursts |
| 21 | Composite Register, Sheared Codebook | invert affine field map; Hamming syndrome correction |
| 22 | Packed Oracle, Rotated Bit Bus | unpack fields, reuse the VM solver; bit permutation by consensus |
| 23 | Ghost Instrument, Mixed Radix | bounded sensor model; mixed-radix digit permutation |
| 24 | State Bus, Binary Lattice | invert state output map; GF(2) affine map inversion |
| 25 | Prism Matrix, Cipher Cages | invert affine map with feedback; Latin grid constraints |
| 26 | Sable Grammar, Fragmented Seating | learn word order from glosses; backtracking |
| 27 | Projection Calc, Weighted Syntax | integer grid from projections; interval DP over a grammar |
| 28 | Glass Orchard, Residue Chronicle | LSBs at fiducial points; affine channel fit, then CRT |
| 29 | Textile Codec, Black Pendulum | MTF and inverse BWT; bounded state search with sensor fit |
| 30 | Sequence Alignment, Calibration Film | edit-distance DP; pixel nibble classifier |
| 31 | Twofold Inventory, Latent Channel | meet in the middle; min-cost hidden-state DP |
| 32 | Triangular Function, Frozen Recurrence | GF(2) bitwise inversion; recurrence fit and forecast |
| 33 | Interaction Ghost, Root Register | bounded integer model fit; scan the field for roots |
| 34 | Twin Choirs, Postfix Scriptorium | sum and product polynomial split; operator mapping via CRC |
| 35 | Matching Vault, Network Projection | signed axis permutation fit; RANSAC adjacency rows |
| 36 | Congruence Matrix, Archive of Echoes | modular tables with CRT; undo whitening, RLE, XOR-delta |
| 37 | Ivory Mosaic, Projective Alphabet | nonogram constraint search; fractional-linear map |
| 38 to 60 | repeats of earlier types | same solvers as above |

Solver: `Ferrite_Cathedral_Solver.zip` (in the challenge folder). `python solve.py Ferrite_Cathedral.json` recovers the dispatch and replays the saved answers. `--recompute` solves all 120 puzzles from scratch. Both gave identical answers and the same flag. Entry 61 decrypts to plain UTF-8 text, which is the flag.

### Traps
- The GCD over all bench rows is 1 because of the false rows. Use pairwise GCDs.
- The dispatch is only the first key, not the flag.
- Answer formats are strict (sorted coordinates, bit strings, coefficient lists joined with `|`). One wrong character changes the whole keystream.
