# Joel's Tuning Fork
category: Forensics
points: 100
author: jasuskixd
file: Joels_Tuning_Fork.wav
flag: BYPASS_CTF{qu137_57r1n95_571ll_51n9}

## Description
A portable recorder recovered from a deserted cabin contains a series of short tones interspersed with unfamiliar calibration sounds. Tommy suspects the recording was used to carry a message rather than music. The original transmission appears to have survived, even though its timing and channels no longer sound as expected.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The WAV is 397,358 bytes but holds only 0.82 s of mono 16 kHz audio (26,208 bytes). The rest is a hidden RIFF chunk `qCFG` with JSON. That JSON describes 6 modulated bursts in the audio, which give a 96-hex-character token, and a 19-page encrypted notebook. The token opens page 1, each page's answer opens the next, and page 19 is the flag.

### 1. Walk the RIFF chunks
`wave.open` stops at the `data` chunk, so we walked the chunk list by hand: `fmt ` (16), `data` (26208) and `qCFG` (371097). Its keys are `calibration`, `bursts`, `symbols`, `templates`, `token` and `notebook`. We saved this chunk as `qcfg.bin`.

### 2. Undo the filter
The calibration says the first 32 frames hold one impulse of amplitude 100 at frame 0, so the first five samples divided by 100 give the filter taps `[4, 0, -1, 0, 2]`.

```
y[t] = 4*x[t] - x[t-2] + 2*x[t-4]
x[t] = (y[t] + x[t-2] - 2*x[t-4]) / 4    # history resets at each burst
```

### 3. Demodulate the bursts
Each burst uses a different mode given in the JSON (amplitude factor 1200, `t = sample / symbol_samples`): two-tone, phase, chirp, pulse position, amplitude and parallel tones. For each symbol we deconvolved and picked the value k in 0..15 with the smallest squared error against `1200 * template_k`. Normalised correlation fails on the amplitude mode, because the value lives in the magnitude and sign.

Each burst scrambles its labels as `k = (a*x + b) mod 16` with `a` odd. The first 3 symbols are the known prefix `[1, 4, 10]`, which fixes `a` and `b`; the next 16 symbols per burst are data. 96 nibbles packed high nibble first give the token:

```
320f4b276528613953d8a6f4e8dd1b69a866d29fc01c840e24f1b6bacaeefd10cf3a8e4231bdbe262bddca1a0f8779b3
```

### 4. The notebook rule
```
key = sha256(prev_answer + salt)
ks  = HMAC-SHA256(key, u16be(n) + u32be(counter))   # counter 0, 1, 2 ...
page = zlib.decompress(base64(body) XOR ks)          # check page sha256
```

The first `prev_answer` is the token; after that it is the exact canonical answer of the previous page. A wrong answer means the next page fails to decrypt.

### 5. Solve pages 1 to 18
Each page is JSON with a description (rules and exact answer format) and evidence. Each also carries a CRC32 or SHA-256 of its answer.

| Page | Puzzle | Method |
|---|---|---|
| 1 | Spread spectrum | Two DSSS frames, pilot timing, despread, Hamming(7,4), CRC32 |
| 2 | FIR and ring buffer | 9-tap filter by RANSAC, de-rotate, invert |
| 3 | Dual-tone | Training symbols, clock factor 640/624, short/long timing |
| 4 | Hamming serializer | Bit permutation and polarity by majority vote |
| 5 | Linear model | Feature pair search with RANSAC, 30/44 rows fit |
| 6 | Convolutional code | Learn masks, Viterbi with 16 states |
| 7 | Affine over F257 | 6x6 matrix by RANSAC, 5 bad cells |
| 8 | Circular convolution | 17-tap kernel from one probe |
| 9 | Substitution and permutation | Consistent mapping from probe pairs |
| 10 | 32-bit permutation and XOR | Per-bit match across probes |
| 11 | 8-lane transpose and XOR | Majority vote, 48 bytes at offset 256 |
| 12 | Permuted base32 | Alphabet from calibration, CRC-valid records |
| 13 | Differential QPSK | Phase steps per 48-sample block |
| 14 | Chirp modem | 32 slopes, codebook from the pilot |
| 15 | Fragment carving | De-whiten, RLE, XOR-delta, CRC parent chain |
| 16 | Canonical Huffman | Brute lengths {4,5,6,7} and two bursts |
| 17 | Reed-Solomon stripes | 8 groups of 12 shards, 2 bad per group |
| 18 | PPM film | Undo row shifts, red channel to nibbles |

Page 18's answer unlocks page 19, which is the flag.

### Traps
- `wave.open` never shows the 371 KB `qCFG` chunk. Walk the RIFF chunks by hand.
- Page 4 wants indices and polarity in the real output-bit order, not the exported plane order.
- Page 17 wants bare shard names such as `24VLZKY8J`, not file paths.
- When a format is unclear, try variants against the next page's decryption, since only a byte-exact answer works.
