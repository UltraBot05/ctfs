# Mercy's Last Resonance
category: Forensics
points: 150
author: jasuskixd
file: Mercys_Last_Resonance.wav
flag: BYPASS_CTF{7h3_r3pl4y_4w4k35_wh47_7h3_w0rld_f0r907}
solver: writeup/mercy_solver

## Description
In the ruined corridors of Saint Mary's Hospital, a Firefly recorder preserves a sequence of damaged diagnostic sweeps. Its technicians recorded an experiment in the relationships between their original signals before sealing a final message. The surviving recording is all that remains. Recover what the waves remember.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The WAV carries a custom `MRCY` chunk that explains how to read the first part of the audio. That part decodes to a JSON file with the rules for everything after it. The rest of the audio is 8 signals mixed together 240 times. We separate them, measure how each one's frequency changes, and turn the results into three decryption keys in a row. The third one opens the flag.

Run it all with `python solve.py Mercys_Last_Resonance.wav` from `writeup/mercy_solver/`. It needs numpy and takes about 25 seconds. The scripts `s1.py` to `s5.py` match steps 1 to 6 below.

### 1. Read the MRCY chunk
Walking the RIFF chunks gives `fmt`, `MRCY` (1029 bytes of JSON) and `data`. Treat the left channel as the real part and the right channel as the imaginary part of one complex signal at 24000 Hz. The JSON gives the layout: 980 pages, 35 symbols per page, 96 frames per symbol. Each page is a pilot symbol (256), the page index (low, then high), then 32 observations.

### 2. Decode the pages (s1.py)
Each symbol is a tone whose pitch rises steadily:

```
phi[n+1] - phi[n] = 2*pi*(700 + 320*a + 250*b*n/96) / 24000
symbol = 17*a + b,  a in 0..15,  b in 0..16,  symbol <= 256
```

Build all 257 possible tones, correlate each 96-frame block with them and take the strongest. Some pages have the two channels wired the wrong way round, so test the block and its complex conjugate and keep the stronger one for the whole page.

The 32 observations are values at x = 1..32 of a polynomial of degree 23 modulo 257, with up to four wrong. Berlekamp-Welch corrects them. Join the coefficients in page index order, cut to 23514 bytes and zlib-inflate. The result is a JSON file with the rules used in every step below.

### 3. Separate the signals (s2.py)
From frame 3292800 there are 240 recordings of 8369 frames each: 24 banks with 10 receivers per bank. For each recording:

1. Try all 8 wirings (swap channels, flip either sign) and a delay of 0 to 31 frames. Only one choice matches the 11-frame `sync_iq` pattern exactly.
2. Read the bank `b` and receiver `r` from the first frame after the sync, which is `(1000 + 73*b, -700 - 41*r)`.
3. Read the 120 calibration frames (8 sources, 3 repeats, 5 frames). The median of the 3 repeats removes the damaged samples. Dividing by 2500 gives the mixing matrices M0, M1 and M2.

The receivers then follow this rule, where S is the 8 unknown signals:

```
Y[n] = M0*S[n] + M1*S[n-1] + M2*S[n-2]
```

Work forward from n = 0. Subtract the two known terms, drop receivers marked `[32767, 32767]`, solve for S[n] by least squares and round to whole numbers.

### 4. Fit each signal's frequency (s3.py)
The phase step between neighbouring frames gives a frequency at each moment. The JSON says it follows this curve:

```
x = n/8192
u = x + clock*x*(1-x)/16
f = P(u) / (1 + rho*u/4)
```

`clock` is -3 to 3. P has degree 2 in banks 0 to 7 and degree 3 in the others. `rho` is 0 in banks 0 to 15 and 1, 2 or 3 in banks 16 to 23. Try every `clock` and `rho` for a bank, fit P by least squares, round coefficient k to a multiple of 16^k, and keep the setting with the smallest error.

### 5. Find the route and open the audit (s4.py)
Subtract the curves of each bank in pairs. Exactly four pairs per bank give `g * product(16*u - root)` with small whole-number roots. Each such pair is one edge: its first root minus 1 is the start state, its last root minus 12 is the end state, and it has an area computed from the same roots.

Choose one edge per bank so that each end state equals the next start state, beginning at 2 and finishing at 1. Two checksums from the JSON must also match (18769 modulo 65521 and 31463 modulo 65519). There are too many routes to list, so build the first 12 banks and the last 12 banks separately and join the halves whose sums agree.

### Envelope rule
```
key    = SHA256(compact JSON of the chosen records)
stream = HMAC-SHA256(key, counter as 4 bytes, big endian), counter = 0, 1, 2...
plain  = ciphertext XOR stream
```

All three locked parts use this rule, and each comes with the SHA-256 of its plaintext, so you know at once whether the key was right. The 24 route edges open the audit.

### 6. The last two locks (s4.py, s5.py)
The audit has 113 weighted equations that link neighbouring banks. Pick one of the 8 curves in each bank so that the total weight of broken equations is as small as possible. Dynamic programming over the last two banks finds the minimum, 48, which is the value the audit states. Those 24 choices, with their partner curves, open the polarity ledger.

The ledger lists 56 edges. Each has a weight, the first 24 bytes of the SHA-256 of its JSON, and some of the weights add up to a given number. Finding which ones is a subset sum with 192-bit numbers, which LLL lattice reduction solves. For every chosen edge, swap its two curves. The resulting list is the key to the final envelope, which holds the flag.

### Traps
- Test both channel wirings for every page in step 2, not once for the whole file.
- The mixing has memory. Solving `Y[n] = M0*S[n]` alone gives wrong values from the second frame on.
- Feed the 192-bit weights to LLL in steps of 16 bits. With normal floating-point numbers it loses accuracy if you use them whole.
