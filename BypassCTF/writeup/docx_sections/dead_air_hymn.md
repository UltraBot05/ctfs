# Dead Air Hymn
category: Steganography
points: 200
author: jasuskixd
file: Dead_Air_Hymn.wav
flag: BYPASS_CTF{dead_air_hymn_1d946854842a069aa56e4dec90da72fb}
full: writeup/teammate/Dead_Air_Hymn.txt

## Description
A damaged radio in an abandoned safehouse plays a final transmission from the night the evacuation failed.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The WAV carries two layers. In the audio, the stereo difference channel holds a DTMF modem signal whose packets rebuild a short "DISPATCH" key. In the RIFF container, three custom chunks hold a description of that modem and an encrypted archive of 55 records. Each record decrypts with a keystream derived from the answers to the previous record, so all 108 embedded puzzles must be solved in order. Record 55 is the flag. Our write-up `writeup/teammate/Dead_Air_Hymn.txt` is itself a runnable Python script (numpy, scipy) that recomputes every answer from the WAV in about 15 seconds.

### 1. Walk the RIFF chunks
Besides `fmt ` and `data` there are three chunks: `nrly` (JSON for a radio modem called NR2), `nIDX` (JSON describing the archive) and `nARC` (the archive, disguised as 16-bit samples).

### 2. Demodulate the radio
Split the stereo audio. L+R is a loud DTMF decoy with no pilot. L-R holds the real, quieter DTMF signal. The tape runs about 3% slow, so symbols are longer and tones lower than nominal. Our solver scans stretch factors from 0.9 to 1.1 and keeps the one where the first 16 symbols give 16 different keys with the most tone energy.

- The first 16 tones are a pilot meaning hex 0 to F in order. That is the key-to-nibble table, and it is not keypad order.
- Eight packets follow, separated by silences. Symbols alternate between 480 and 600 nominal samples.
- A packet is sync `DABCA1`, three hex digits of length, then a Hamming(7,4) body sent bit-plane by bit-plane (all first bits, then all second bits, and so on).
- The body is `"NR" | index | total | stream CRC32 | length | data | CRC32`.

Two of the eight packets are fakes with valid packet CRCs. Only one combination matches the stream CRC32, and inflating it gives the `DISPATCH-...` string.

### 3. Unpack the archive
Keep the low nibble of every `nARC` sample, join nibbles high first, and split into 55 blocks of `<u32 LE length><data>`.

### Record keystream rule

```
ks  = shake_256(b"DH" + struct.pack(">I", n) + prev.encode()).digest(len(c))
rec = zlib.decompress(bytes(x ^ y for x, y in zip(c, ks)))
```

`prev` is the dispatch for record 1, then the previous record's answers in printed order joined with newlines, so a wrong answer makes the next inflate fail.

### 4. Solve the puzzle records
Records 1 to 54 each hold two puzzles in `NRC4` format, 108 in total and 94 distinct kinds. Each puzzle states its own rules and answer format. Our script has one `@solver("Name")` function per kind. The same few methods solve most of them:

| Method | Used for |
|---|---|
| Majority vote | bit or byte permutations with XOR masks, affine maps |
| RANSAC | linear models with false rows over Z, GF(p), GF(2) |
| Berlekamp-Welch | polynomials and rational functions with false points |
| L1 linear programming | sparse false readings |
| Meet in the middle | subset sums |
| Dynamic programming | alignment, parsing, Viterbi, hidden states |
| Search with propagation | nonogram, cages, polyomino tilings, assignment, scheduling |
| FFT and tone correlation | the audio puzzles |
| Supplied CRC32 or SHA-256 | choosing between remaining candidates |

Record 55 is not `NRC4` and decrypts straight to the flag text.

### Traps
- L+R is loud and decodes as DTMF, but it has no valid pilot. The real signal is the quieter L-R.
- The tape runs about 3% slow. Scale both the symbol lengths and the DTMF tone frequencies by the fitted factor before demodulating.
- Two packets are valid-CRC fakes. Only the stream CRC32 picks the right set.
- Reversible Loom: "rotated left" means an integer rotate-left of the row.
- Chirp Alphabet: each recorded symbol has its own phase, so compare spectral magnitudes, not raw waveforms.
