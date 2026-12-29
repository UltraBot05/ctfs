# Seattle Subway Echo
category: Forensics
points: 150
author: jasuskixd
file: Seattle_Subway_Echo.wav
flag: BYPASS_CTF{7h3_w4ll5_wh15p3r_84ck}
full: writeup/Seattle_Subway_Echo_Writeup_Full.txt
solver: writeup/Seattle Subway Echo

## Description
Beneath the ruined streets of Seattle, a recording device captured overlapping sounds from a deserted subway passage. The tunnel carried each sound along several paths, leaving echoes that obscure the sources of the original transmission. A few isolated sounds were recorded before the interference began. The message itself remains buried in the recording, waiting for someone to recover its original form.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The WAV is 425,414 bytes but holds only 6,272 bytes of audio. Two extra RIFF chunks carry the instructions (`bCFG`) and an encrypted archive (`bDAT`). Undoing the two-source echo in the short audio gives a hex token that decrypts `bDAT` into a second WAV. That WAV is dual-tone Base32 for a `DISPATCH-...` string, which opens a chain of 19 encrypted stages. Stages 1 to 18 each hold two puzzles, and stage 19 is the flag. Our scripts are in `writeup/Seattle Subway Echo/` and need only NumPy. The full run takes about 30 seconds:

```
python -I "Seattle Subway Echo/run_all.py" Seattle_Subway_Echo.wav
```

### 1. Walk the RIFF chunks
Walking past the `data` chunk shows `fmt` (16), `data` (6,272: stereo, 16-bit, 16 kHz, 1,568 frames), `bCFG` (3,145 bytes of JSON) and `bDAT` (415,936 bytes, entropy 7.9996 bits/byte). `bCFG` describes the audio layout and the archive encryption.

### 2. Measure and invert the echo
The audio is 14 segments of 112 frames, with two sources and two microphones. In each segment, source 0 alone sends an impulse of 100 at frame 0, source 1 alone sends one at frame 20, and from frame 40 both send data, one symbol pair every 4 frames, 14 pairs.

```
H[d][mic][0] = y[0  + d][mic] / 100
H[d][mic][1] = y[20 + d][mic] / 100      d = 0..13
```

An isolated impulse records the echo pattern directly, and the longest delay is 13 frames, so the first echo dies out before the second impulse. Then we inverted it sample by sample:

```
x[t] = H[0]^-1 * ( y[t] - sum over d>=1 of H[d] * x[t-d] )
```

Earlier samples are already known at time t, so their echoes can be subtracted, leaving a 2x2 system. `s0.py` uses `Fraction`, because each result feeds the next and float error would build up.

### 3. Read the token and decrypt bDAT
Per `bCFG`, the high nibble is `x0/70 + 8` and the low nibble is `x1/70 + 8`. All 392 values are exact multiples of 70, which confirms the inversion. 14 segments of 14 bytes give a 196-byte token, written as lowercase hex.

```
key    = SHA256(token_hex as ASCII)
stream = HMAC-SHA256(key, nonce || u32be(counter)), counter from 0
plain  = zlib_inflate(bDAT XOR stream)
```

The output is a 427,694-byte WAV whose SHA-256 matches `bCFG`.

### 4. Decode the dual-tone Base32
The inner WAV has chunks `ecOR` (JSON) and `ecAR` (19 length-prefixed ciphertexts). The audio is mono, 8 kHz, in 384-sample blocks. Each symbol is the pair (strongest FFT bin in 12..19, strongest FFT bin in 32..39). The first 32 blocks are a pilot sending `A-Z2-7` in order, which gives the pair-to-letter table. The other 92 blocks decode to `DISPATCH-056C3A5BCCB80AF4F448202B60023B0B7C2BD61C4EA6D1E6`, whose CRC32 matches `dispatch_crc`.

### 5. Walk the stage chain
```
stream = SHAKE256(b"EC" || u32be(stage) || previous)
plain  = zlib_inflate(ciphertext XOR stream)
```

For stage 1, `previous` is the dispatch. After that it is the stage's answers joined by LF, with no trailing LF. A wrong answer gives bytes that do not inflate, so each stage checks the one before. Most puzzles also carry a CRC32 or SHA-256. RANSAC below means solving from a random subset and keeping the model that breaks only the stated number of samples.

| Stage | Record | Method |
|---|---|---|
| 1 | Rational Refraction | Berlekamp-Welch for a rational function, cancel common factor, 12 faults |
| 1 | Rotated Bit Bus | Match each output bit to an input bit and polarity |
| 2 | Prism Matrix | Port order by majority, affine map mod 31 by RANSAC, undo block chaining |
| 2 | Broken Telegraph | 24 length assignments x burst positions, canonical Huffman, CRC32 |
| 3 | Resonance Kernel | 9 taps plus bias by RANSAC, 96 rotations, CRC32 |
| 3 | Fractional Press | Arithmetic decoding with exact fractions |
| 4 | Differential Phase | FFT phase difference between blocks, pilot gives dibit map |
| 4 | Unwritten Parities | Linear system over GF(2) |
| 5 | Numbered Shares | Find x from two position fields, Berlekamp-Welch, 9 faults |
| 5 | State Echo | Output table from first emissions, next state by majority |
| 6 | Chirp Alphabet | Fit the chirp slope of each 79-sample block |
| 6 | Reordered Alphabet | Base32 alphabet from examples, keep CRC-valid records |
| 7 | Lane Permutation | Byte position and XOR mask per lane by majority |
| 7 | Phantom Clock | Brute force x, v and divisor, vote on sensor bias |
| 8 | Binary Lattice | GF(2) RANSAC per output bit, invert 20x20 affine map |
| 8 | Textile Codec | Expand MTF index runs, undo MTF and BWT, follow CRC parent chain |
| 9 | Eight-Lane Stegogram | Bit permutation and mask, Hamming(7,4) |
| 9 | Circular Multiplication | Solve 17-tap kernel mod 257, invert convolution |
| 10 | Residue Chronicle | Calibrate channels, CRT on random subsets of 16, 5 false channels |
| 10 | Field of Mirrors | Vote for the prime, then unordered pairs (below) |
| 11 | Differential Stream | Undo XOR delta, keep CRC-valid frames, follow parent links |
| 11 | Quadrature Watermark | One or two active FFT bins per block, pilot gives map |
| 12 | Frozen Recurrence | Order-11 recurrence by RANSAC |
| 12 | Phase Mesh | Vote each node's phase over two-step paths, 260 false edges |
| 13 | Column Cipher | Position permutation that gives a consistent substitution |
| 13 | Quiet Carrier | Despread, deinterleave, Hamming(7,4), CRC32 |
| 14 | Unglossed Register | Remove impossible splits until each symbol has one string |
| 14 | Trellis Echo | Brute force mask and polarity per channel, Viterbi |
| 15 | Carry Cipher | a from sample differences, brute force restart value |
| 15 | Sheared Codebook | Bit order and polarity, Hamming(7,4), CRC32 |
| 16 | Nonlinear Parity | 37 monomials of degree 2 or less per bit, GF(2) RANSAC |
| 16 | Interaction Ghost | RANSAC over all 15 feature pairs, 14 false rows |
| 17 | Archive of Echoes | Parse fragments both ways, SHA-256 picks the parent path |
| 17 | Parity Cathedral | Unordered pairs (below), 9 false pairs |
| 18 | Scarred Inscription | Minimise total edit distance to the copies, CRC32 |
| 18 | Spectrum Card | Tone pairs from training (clock factor 0.975), search start and symbol length |

### Unordered pairs (stages 10 and 17)
```
S = f + g,  P = f * g
f, g = (S +- sqrt(S^2 - 4P)) / 2
```

We do not know which value belongs to f or g, but their sum and product do not depend on order. Berlekamp-Welch recovers S and P as polynomials, and a polynomial square root separates f and g.

### Traps
- State Echo (stage 5): elimination alone leaves every state possible. The noisy second emissions are needed as votes.
- Chirp Alphabet (stage 6): comparing blocks directly with the pilot gives a wrong message, because each block has its own starting phase. Compare slopes.
- Textile Codec (stage 8): a run is a repeated MTF index, not a repeated character, so each repeat needs its own move-to-front step. The other reading makes 10 of 16 blocks fail CRC and looks like damaged data.
- Quiet Carrier (stage 13): the second frame also has a clean sync. Only the CRC32 shows which frame is real.
