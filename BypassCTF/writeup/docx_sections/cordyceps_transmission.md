# Cordyceps Transmission
category: Cryptography
points: 150
author: jasuskixd
file: Cordyceps_Transmission.dat
flag: BYPASS_CTF{4_wh15p3r_5urv1v3d_7h3_5p0r35}
full: writeup/Cordyceps_Transmission_Writeup.txt

## Description
A terminal recovered from an abandoned Cordyceps research site contains fragments of a Firefly dispatch that never reached its destination. The communication channel suffered repeated failures, leaving damaged symbols and incomplete records throughout the transmission. The sender anticipated some of these failures and built protective measures into the dispatch. Enough of the original information may still survive to recover the report.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The `.dat` is a container: 11 error-correcting-code records, an HMAC-encrypted outer archive, and inside that a dispatch code plus a 20-entry SHAKE256 chain. Decoding the 11 records gives a token that opens the outer archive. The archive holds eight noisy polynomial blocks that decode to a dispatch string, which opens inner entry 1. Entries 1 to 19 hold two puzzles each, and their answers key the next entry. Entry 20 is the flag. No hash or cipher is attacked. Every key comes from solving the step before it.

### 1. Split the container
The file starts with `SPC9`, then a little-endian uint32 JSON length (8482), the JSON metadata, and 84260 bytes of ciphertext from offset 8490.

```python
size = int.from_bytes(data[4:8], "little")
metadata = json.loads(data[8:8 + size])
ciphertext = data[8 + size:]
```

### 2. Decode the 11 outer records
For most records the message space is tiny, so we encoded every candidate message and took the nearest codeword by Hamming distance (`(c ^ w).bit_count()`). Message integers are written MSB-first in exactly `message_bits` bits.

| Record | Code | Bytes | Method |
|---|---|---|---|
| 1 | extended Hamming | 9 | nearest of 16 codewords |
| 2 | BCH-like cyclic | 9 | carryless multiply by the generator, 128 candidates |
| 3 | binary Golay | 9 | same, 4096 candidates |
| 4 | Reed-Muller first order | 9 | 64 candidates |
| 5 | unstructured linear code | 9 | XOR of basis rows, 512 candidates |
| 6 | convolutional | 18 | Viterbi, 4 states, `parity(z&7)`, `parity(z&5)` |
| 7 | evaluation code over F257 | 14 | Berlekamp-Welch, 5 false values |
| 8 | quaternary majority | 12 | majority of 7 copies per digit |
| 9 | product parity tiles | 12 | flip the odd row and odd column crossing |
| 10 | canonical prefix stream | 12 | rebuild canonical Huffman, decode nibbles |
| 11 | punctured parity | 16 | test all 256 bytes against the checks |

That gives 129 bytes. Their lowercase hex (258 characters, no `0x`) is the token.

### Berlekamp-Welch
With a monic error-locator `E` whose roots are the bad points, every observation satisfies `N(x) = y * E(x) mod 257`, where `N = P * E`.

The equation is linear in the coefficients of `N` and `E`, so Gaussian elimination and the division `N / E` give `P`. A bad `x` drops out because `E(x) = 0` there.

### 3. Unseal the outer archive
The archive descriptor gives the scheme. `key = SHA256(token)`, the keystream is HMAC-SHA256 blocks over `nonce || counter` (4-byte big-endian, from 0), XOR, then zlib. The result is 109567 bytes and its SHA-256 `8ab3dcc5...a2270a` matches the digest in the metadata.

### 4. Recover the dispatch
The decrypted JSON has eight blocks, each a degree-7 polynomial over F257 with null erasures and five wrong values. The same Berlekamp-Welch decoder recovers each block. Concatenate the coefficients and trim to 57 bytes. The CRC32 is 3267155675, which matches the configuration:

```text
DISPATCH-A836A0D8EB07744711BE21F4D29E8EC2E191732CFEA89A7B
```

### 5. Walk the inner chain
```python
mask = hashlib.shake_256(b"SC" + seq.to_bytes(4, "big") + previous).digest(len(ct))
```

XOR the base64-decoded entry with the mask and inflate. Entry 1 uses the dispatch as `previous`. After that, `previous` is the two canonical answers joined by one LF, with no trailing LF. A wrong comma or leading zero stops the next entry from inflating.

### 6. Solve the 38 inner puzzles
We reused solvers from earlier challenges where a puzzle type had appeared before, and wrote new ones for the rest.

| Record | Puzzles | How solved |
|---|---|---|
| 1 | Projective Alphabet, Interaction Ghost | fractional-linear map by consensus, 257 = infinity; try 15 feature pairs, model with exactly 14 bad rows |
| 2 | Unglossed Register, Eight-Lane Stegogram | backtrack 2 to 4 letter splits; match bits to logical bits, Hamming correction |
| 3 | Binary Lattice, Affine Transport | consensus GF(2) fit of 20 output bits; invert odd multiplier mod 256, undo XOR chaining |
| 4 | Sheared Codebook, Projection Calc | infer bit index and polarity, correct, CRC32; integer grid 0..3 from projections |
| 5 | Exponent Ledger, Rotated Bit Bus | discrete logs, invert exponents mod 65536; bit column matching |
| 6 | Textile Codec, Archive of Echoes | MTF, inverse BWT, CRC chain; undo whitening, RLE, XOR-delta, parent chain |
| 7 | Parity-Coupled Permutation, Latent Channel | affine GF(2) fit on 32 bits; Viterbi-style DP |
| 8 | Feedback Alphabet, Column Cipher | recover key period and restart value mod 251; permutation plus substitution |
| 9 | Prism Matrix, Root Register | lane order and 6-dim affine fit; sort the nine roots |
| 10 | Anonymous Erasure Rows, Phase Mesh | interpolate degree-5 stripes; vote over paths, find 260 false edges |
| 11 | Carry Cipher, Field of Mirrors | linearise the recurrence; prime, tag map, sum and product split |
| 12 | Broken Telegraph, Extension Field Bus | Huffman lengths and bursts by CRC; affine map over GF(256) |
| 13 | Residue Chronicle, Circular Multiplication | affine channel fit and CRT; kernel over F257, invert circulant |
| 14 | Weighted Syntax, Unwritten Parities | weighted CYK; GF(2) elimination |
| 15 | Triangular Function, Scarred Inscription | bitwise GF(2) inversion; edit repair checked by CRC32 |
| 16 | Stripe Morgue, Sequence Alignment | Reed-Solomon style column recovery; edit-distance DP |
| 17 | Twin Choirs, Fractional Press | sum and product split; exact arithmetic decoding |
| 18 | Resonance Kernel, Frozen Recurrence | fit and invert causal filter; recurrence fit and forecast |
| 19 | Numbered Shares, Mixed Radix | find sample positions, interpolate degree 11; mixed-radix permutation |

Record 12's Extension Field Bus is where our first pass stopped. It is a 7-dimensional affine map over GF(2^8) with the AES polynomial `0x11B`, not arithmetic mod 256. We fitted each output row from 8 probes in GF(256), checked that exactly 11 cells disagreed, and inverted the matrix. The full per-record roadmap is in section 6 of `writeup/Cordyceps_Transmission_Writeup.txt`.

### 7. Read the flag
After record 19, entry 20 inflates to plain text, which is the flag.

Solver: the complete script in `writeup/Cordyceps_Transmission_Writeup.txt`, run as `python solve.py Cordyceps_Transmission.dat`, standard library only. It solves all 11 outer records, checks the archive SHA-256, rebuilds the dispatch, and solves Extension Field Bus independently. For the other 37 inner puzzles it replays the answers we recovered, and each entry still has to decompress.

### Traps
- BCH and Golay encoding use carryless (XOR) polynomial multiplication. Normal integer multiplication gives wrong codewords.
- Extension Field Bus is over GF(256), not integers mod 256.
- The token is lowercase hex of the 129 bytes, hashed as ASCII.
