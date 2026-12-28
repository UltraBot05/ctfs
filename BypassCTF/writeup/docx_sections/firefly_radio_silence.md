# Firefly Radio Silence
category: Forensics
points: 150
author: jasuskixd
file: Firefly_Radio_Silence.wav
flag: BYPASS_CTF{7h3_57471c_l34rn3d_70_51n9}

## Description
A radio recovered from an abandoned Firefly shelter still repeats a series of unfamiliar bursts. At first, the recording sounds like nothing more than interference and static, but someone carefully arranged the transmissions before leaving. Several brief signals recur throughout the recording, suggesting that the damaged audio preserves more of the original message than its appearance would suggest.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The stereo WAV carries extra RIFF chunks. The outer audio holds 16 modulated bursts that give a token, and the token decrypts a second WAV hidden in the `bDAT` chunk. That inner WAV has a DTMF signal that only exists in the side channel `ch0 - ch1`, which decodes to a `DISPATCH-...` string. The dispatch opens a 17-layer SHAKE256 chain of 32 small puzzles, and layer 17 is the flag. Every stage carries its own CRC32 or SHA-256 check. Solvers are in `writeup/firefly_wip/`.

### 1. Recover the token from the outer WAV
Walking the RIFF chunks shows `bCFG` (JSON) and `bDAT` (encrypted). The stereo audio is an integer 2x2 mix of a source and an interference signal. `bCFG` gives the pre-mix values of the first 96 frames, so a least-squares fit gives the mix matrix `[[3,-2],[1,4]]`, and inverting it recovers the source.

The source has 16 bursts in 8 modulation types (FSK, QAM, Walsh, PPM, multitone, PWM, PSK, chirp). Each burst has 16 symbols: 4 training labels `[0,3,5,10]` and 12 data nibbles. We picked each symbol by the nearest template (smallest squared error, not normalised correlation, because QAM energies differ), then solved the affine label map `d = (a*l + b) mod 16` from the training symbols. That gives 96 bytes, and the token is their lowercase hex. Script: `stage1_outer_solver.py`.

```
key = sha256(token)
ks  = HMAC-SHA256(key, nonce || u32be(ctr))   # ctr = 0, 1, 2 ...
inner_wav = zlib.decompress(bDAT XOR ks)
```

The inflated plaintext matched the SHA-256 in `bCFG`.

### 2. Decode the DTMF dispatch from the side channel
The inner WAV (8000 Hz, stereo) has `data`, `nrly`, `nIDX` and `nARC` chunks. `nrly` is JSON describing the line code: pilot `0123456789ABCDEF`, sync `DABCA1`, 3 length digits, Hamming(7,4) column FEC, and packets `NR|idx|total|stream_crc|len|data|crc`, zlib stream.

The loud channel is a decoy. The real tones have opposite polarity on the two channels, so they appear in `S = ch0 - ch1`. The tone grid is DTMF scaled by 0.975: low `678, 750, 834, 918` Hz and high `1178, 1302, 1442, 1594` Hz. Symbol lengths are 492 or 615 samples, so we segmented with a dynamic program that maximises captured Goertzel energy. The pilot decodes to the literal alphabet, which gives the permuted tone-pair to digit map.

Each packet skips 9 symbols (sync plus length), then the digits become bits MSB first, are column de-interleaved and Hamming decoded. All 8 packets pass the `NR` magic and CRC32 check. Two packets are duplicate retransmits; we kept the set whose concatenation matches `stream_crc` and inflated it. Script: `stage2_SOLVED_audio_to_dispatch.py`, which reads the stage 1 output under the name `decoded_Firefly_Radio_Silence.wav`.

```
DISPATCH-6BF8878E29E77858F898C3F0A5BF922B5544684FA871AB5C
```

### 3. Unpack and decrypt the chain
`nIDX` describes the archive. Read `nARC` as little-endian u16 samples, take the low nibble of each, high nibble first, and rebuild 17 `[u32le length | ciphertext]` records. Each decrypted layer is `NRC4` followed by `[u32le length | JSON]` records.

```
ks    = shake_256(b"QB" + u32be(i) + previous).digest(len(ct))
layer = zlib.decompress(ct XOR ks)
```

For layer 1, `previous` is the dispatch. For layer k, it is the two answers of layer k-1 in printed order, joined by `\n` with no trailing newline.

### 4. Solve the 32 puzzles
Layers 1 to 16 hold two JSON puzzles each. Each JSON states its rules and canonical answer format and carries a CRC32 or SHA-256 of the answer.

| Layer | Puzzles | How solved |
|---|---|---|
| 1 | Unglossed Register, Serpentine Film | base32 with permutation and glossary split; boustrophedon read order |
| 2 | Binary Lattice, Reordered Alphabet | GF(2) lattice solve; base32 with permuted alphabet |
| 3 | Lane Permutation, Latent Channel | lane de-permutation; Viterbi minimum-cost path |
| 4 | Projection Calc, Archive of Echoes | grid from noisy projections; block-chain reconstruction |
| 5 | Phantom Choir, Resonance Kernel | detuned differential DTMF; 9-tap FIR deconvolution with RANSAC |
| 6 | Feedback Alphabet, Broken Telegraph | feedback cipher mod 251; canonical Huffman with 4 unknown lengths |
| 7 | Quiet Carrier, Sequence Alignment | CDMA despread and Hamming(7,4); Needleman-Wunsch DP |
| 8 | Unwritten Parities, Fractional Press | GF(2) parity solve; exact arithmetic decoding |
| 9 | Sheared Codebook, Triangular Function | Hamming(7,4) under bit permutation; invert a 24-bit Boolean map |
| 10 | Erased Stripes, Stripe Morgue | RAID-5 XOR recovery; Reed-Solomon over GF(257) |
| 11 | Circular Multiplication, Spectrum Card | circular convolution over F257; dual-tone with training calibration |
| 12 | Calibration Film, Numbered Shares | PPM symbols with row shifts; degree 11 over GF(65537) with RANSAC |
| 13 | Column Cipher, Scarred Inscription | brute 7! permutations; edit-distance-2 balls with CRC32 |
| 14 | Transposed Bitplanes, Glass Orchard | bit permutation and mask; BMP lattice stego |
| 15 | Rotated Bit Bus, Chirp Alphabet | 32-bit permutation and mask; LFM chirp matched filter |
| 16 | Parity Cathedral, Textile Codec | two polynomials via sum, product and poly sqrt; inverse BWT, MTF, RLE |

One solver per puzzle is in `solve_p1.py` to `solve_p32.py`; `drv.py` chains them from `answers_layers.json`. With layer 16's answers as the key, layer 17 decrypts to the raw flag.

### Traps
- The loud channel of the inner WAV is a decoy. Decoding it gives nothing; use `ch0 - ch1`.
- The tone-pair map is not the keypad layout. Only the pilot, read on the side channel, gives it.
- `previous` for layer k is only layer k-1's answers, not all answers so far.
- Layer 17 is not an `NRC4` container. Print it raw.
