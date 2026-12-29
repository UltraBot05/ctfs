# Saint Mary's Circuit
category: Reverse Engineering
points: 150
author: jasuskixd
file: Saint_Marys_Circuit.vcd
flag: BYPASS_CTF{7h3_pul53_r3fu53d_70_d13}
full: writeup/Saint_Marys_Circuit_Writeup.txt

## Description
A signal recorder found beneath Saint Mary's Hospital captured the last activity of an unfamiliar research circuit. The laboratory equipment was damaged during the evacuation, and several signal lines appear to have changed their behavior. The surviving trace includes repeated activity and readings from before the failure. Within those observations, the circuit may have preserved the results of its final operation.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The VCD contains a `CONFIG9` JSON comment and a large base64 blob in a `SEALED9` comment. Decoding the 16 signal modules gives a hex token, and the token decrypts the blob into a second VCD. That VCD has the same structure as Feral Circuit: calibration bytes give a bus wiring, the wiring decodes a dispatch string, and the dispatch opens a chain of 21 encrypted records. Records 1 to 20 hold two puzzles each, and record 21 is the flag.

### 1. Sample the first VCD
`CONFIG9` lists 16 modules, each with its own active clock edge, calibration words, start sequence number and data word count. A sample counts only when the clock moves to the module's active edge, the valid line is 1 and the module ID matches. The calibration line separates training words from data.

### 2. Undo the wiring, Gray code and Hamming
The 12 data bits are permuted and partly inverted by a constant mask. Training starts with 0 and then the twelve powers of two. The word for logical 0 is the mask itself, and XOR-ing each later training word with the mask shows which physical bit carries each logical bit. For example, 0x910 and 0x930 differ in 0x020, so logical bit 0 is physical bit 5. The remaining training words confirm the map.

Sample indices are Gray coded: `index = (gray_to_binary(g) - start_seq) % 256`. Sort by index. Each 12-bit word is Hamming(12,8) with parity at positions 1, 2, 4 and 8. The XOR of the positions of all set bits is the syndrome, and a nonzero syndrome names the bit to flip. Finally each decoded byte is the XOR difference from the previous original byte, starting from 0 in each module. Joining all modules gives 192 bytes, written as a 384-character lowercase hex token.

### First layer key
```
key    = SHA256(token as ASCII)
stream = HMAC-SHA256(key, nonce || u32be(counter)), counter from 0
inner  = zlib_decompress(base64(SEALED9) XOR stream)
```

The result is a 2,621,185-byte VCD with SHA-256 `d13345dc...5c15ddc0`, which matches the hash in `CONFIG9`.

### 3. Decode the second VCD
Its `CONTROL` comment defines three modes: mode 0 holds reference and scrambled bus byte pairs, mode 1 the scrambled dispatch, mode 2 the archive in 256-bit words. The calibration contains 11 wrong bits. For each logical and physical bit pair, the cost is the smaller of the agreement and disagreement counts. Testing all 8! = 40,320 permutations gives the lowest-cost wiring `5,7,1,6,3,0,4,2` with exactly 11 errors. Polarity follows from whether agreement or disagreement is the majority.

The mode 1 bytes decode to `DISPATCH-23C8802C1B0D8781FA036B3E47C39487102BAC16EC44EFC9`, whose CRC32 matches `CONTROL`. Concatenate the mode 2 words as 32-byte big-endian values, trim to 283,735 bytes and split into 21 records with 4-byte big-endian lengths.

### Record key
```
stream = SHAKE256(b"QC" + u32be(record) + previous)
plain  = zlib_decompress(ciphertext XOR stream)
```

For record 1, `previous` is the dispatch. After that it is the two answers joined by one newline with no trailing newline. Each puzzle record is an `FWR3` container of `SPEC` and `DATA` sections.

### 4. Solve the 40 puzzles
Most puzzles follow one pattern: recover an unknown mapping from examples, ignore the corrupted readings, then reverse the transformation. In record 1, for instance, we tried all 720 operator mappings for six tags and kept the one with exactly five wrong calibration results.

| Record | Puzzle 1 | Puzzle 2 |
|---|---|---|
| 1 | Postfix Scriptorium: test operator mappings | Resonance Kernel: fit 9 taps and bias, try rotations, undo filter |
| 2 | Clockwork Oracle: infer opcodes and wiring, reverse | State Bus: rebuild the lookup table |
| 3 | Halfword Machine: reverse 16-bit instructions | Binary Lattice: binary linear equations |
| 4 | Parity-Coupled Permutation | Predicate Machine: recover predicates, reverse |
| 5 | Sheared Codebook: bit planes plus Hamming | Latent Channel: minimum-cost state path |
| 6 | Integer Lifts: undo in reverse | Composite Register: affine map mod 257 |
| 7 | Feedback Alphabet: period and coefficient search | Noncommuting Operations: undo modular updates |
| 8 | Reversible Loom: rule and rotation, reverse | Prism Matrix: channel order and affine map |
| 9 | Masked Parity Volume: XOR recovery of erased bytes | Physical Instruction Bus: decode fields, reverse |
| 10 | Broken Telegraph: Huffman lengths, repair bursts | Feedback Cell: modular linear algebra |
| 11 | Rational Refraction: error locator plus rational interpolation | Frozen Recurrence: fit from clean seeds |
| 12 | Trellis Echo: Viterbi decode | Black Pendulum: reverse integer motion |
| 13 | Circular Multiplication: invert convolution | Rotated Bit Bus: wiring and rotations |
| 14 | Locked Circuit: Dijkstra over maze, keys, doors, switches, time | Unwritten Parities: GF(2) elimination |
| 15 | Projection Calc: grid from totals and noisy projections | Parity Cathedral: error-correcting interpolation |
| 16 | Nonlinear Parity: quadratic Boolean fit | Serial Operators: invert affine ops |
| 17 | Extension Field Bus: elimination in GF(256) | Phase Mesh: two-hop estimates and voting |
| 18 | Carry Cipher: coefficients, reverse feedback | Spectrum Card: decode dual-tone WAVs |
| 19 | Network Projection: graph from linear measurements | State Echo: Mealy transition table |
| 20 | Field of Mirrors: prime, tags and polynomials from symmetric sums and products | Packed Oracle: decode packing, reverse VM |

### 5. Reproduce
`code.py` (appendix of our write-up, Python 3.10+ and NumPy) takes the original zip or the VCD and solves everything from scratch, with one function per puzzle and seeded random sampling. The maze in record 14 is the slowest part. Record 21 decrypts to the flag.

### Traps
- The 11 wrong calibration bits mean no single reference pair can be trusted. Score whole permutations.
- Answer serialisation must match the SPEC exactly. One wrong character breaks the next record.
