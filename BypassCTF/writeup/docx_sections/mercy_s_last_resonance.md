# Mercy's Last Resonance
category: Forensics
points: 150
author: jasuskixd
file: Mercys_Last_Resonance.wav
flag: BYPASS_CTF{7h3_r3pl4y_4w4k35_wh47_7h3_w0rld_f0r907}

## Description
In the ruined corridors of Saint Mary's Hospital, a Firefly recorder preserves a sequence of damaged diagnostic sweeps. Its technicians recorded an experiment in the relationships between their original signals before sealing a final message. The surviving recording is all that remains. Recover what the waves remember.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The 24 kHz stereo WAV has a custom `MRCY` chunk with JSON that describes stage 1: 980 pages of FSK chirp symbols carrying Reed-Solomon style codewords over F_257. The audio after the stage 1 pages is a second stage of mixed passes that must be unmixed. Unmixing leads to an encrypted audit, then a polarity ledger, and a lattice-reduced subset sum decrypts the final envelope. Our write-up for this one is short, so the later stages below are as detailed as our notes allow.

### 1. Read the MRCY chunk
Walking the RIFF chunks gives `fmt`, `MRCY` (1029 bytes of JSON) and `data`. The JSON gives the register layout:

- 24000 Hz, 96 frames per symbol, 35 symbols per page, 980 pages,
- page layout: pilot (256), low page index, high page index, 32 observations,
- the waveform and symbol rule below,
- 23514 compressed bytes, and the second stage starts at frame 3292800.

### 2. Demodulate the stage 1 pages
Each symbol is a complex tone whose frequency ramps across the symbol:

```
phi[n+1] - phi[n] = 2*pi*(700 + 320*a + 250*b*n/96) / 24000
symbol = 17*a + b,  a in 0..15,  b in 0..16,  symbol <= 256
```

The initial phase is unknown, and the quadrature wiring may invert the orientation for a whole page, so each page has to be tried both ways. The pilot symbol (256) marks the page start and the two index symbols give the page number in radix 257.

### 3. Repair and inflate
The 32 observations of a page are evaluations at x = 1..32 of a polynomial of degree at most 23 over F_257, with at most four values altered. 24 coefficients from 32 points leaves room to correct exactly 4 errors, so a standard Reed-Solomon decode recovers each page. Concatenate the coefficient bytes in page index order, trim to 23514 bytes and zlib-inflate.

### 4. Unmix the 240 passes
The audio after frame 3292800 holds 240 passes. We undid the wiring and lag of each pass using its sync words, read the bank and receiver fields, built the 3-tap 10x8 mixing matrices and solved for the sources sample by sample. Erasure marks can have flipped signs.

### 5. Find the route and decrypt the audit
Each source's phase was fitted to `P(u) / (1 + rho*u/4)`. We found the 4 intersection pairs per bank and picked the route that passes both checks, then decrypted the audit with SHA256/HMAC.

### 6. Final two locks
The audit is a weighted constraint problem with a minimum of 48, solved by dynamic programming, which opens the polarity ledger. The last step is a 56-item subset sum, solved with LLL lattice reduction, which decrypts the final envelope that holds the flag.

### Traps
- A page may have inverted quadrature. Try both orientations before decoding a page.
- Erasure marks in stage 2 can carry flipped signs.
