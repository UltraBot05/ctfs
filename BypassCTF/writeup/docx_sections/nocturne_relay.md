# Nocturne Relay
category: Steganography
points: 250
author: jasuskixd
file: Nocturne_Relay.wav
flag: BYPASS_CTF{nocturne_relay_155faf4e66694bf62f8d6094d2c275e6}
full: writeup/teammate/Nocturne_Relay.txt

## Description
An abandoned radio station breaks years of silence. Its final transmission carries a message from someone long presumed dead.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
This is the bigger sibling of Dead Air Hymn and uses the same NR2 radio modem and archive layout. A DTMF signal hidden in the stereo difference channel rebuilds a "DISPATCH" key. Custom RIFF chunks hold an encrypted archive of 61 records, each unlocked by the answers to the previous one. Records 1 to 60 hold 120 puzzles of 73 kinds, and record 61 is the flag. Our write-up `writeup/teammate/Nocturne_Relay.txt` is a runnable Python script (numpy, scipy) that recomputes everything from the WAV in about 15 seconds. It also lists the two puzzle names in each of the 60 records.

### Stages

| Stage | What it is | How we solved it |
|---|---|---|
| RIFF chunks | `nrly` (modem JSON), `nIDX` (archive JSON, 61 records), `nARC` (archive as 16-bit samples) | Walk the chunk list past `fmt ` and `data` |
| Decoy audio | L+R: loud DTMF with no valid pilot | Ignore it |
| Real audio | L-R: DTMF about 2.4 times quieter, 8 kHz, 52.7 s | Subtract the channels |
| Tape speed | Every symbol 2.75% longer, every tone lower by the same factor | Scan stretch factors, keep the one where the pilot gives 16 distinct keys |
| Pilot | First 16 tones mean hex 0 to F in order (keys `1A57BC032*4#8D96`) | Build the key-to-nibble table |
| Packets | Eight packets, out of order, symbols alternating 480 and 600 nominal samples | Split on silences |
| Packet format | Sync `DABCA1`, 3 hex length digits, Hamming(7,4) body sent bit-plane by bit-plane | Decode, check per-packet CRC32 |
| Dispatch | Six packets needed; numbers 2 and 5 arrive twice, all eight CRC-valid | Try combinations until the stream CRC32 matches, inflate to `DISPATCH-...` |
| Archive | Low nibble of each `nARC` sample, high nibble first, 61 blocks of `<u32 LE length><data>` | Unpack |
| Records 1 to 60 | Two puzzles each, keyed by the previous answers | One solver function per puzzle kind |
| Record 61 | Plain flag text | Print it |

### 1. Rebuild the dispatch
Body layout is `"NR" | index | total | stream CRC32 | length | data | CRC32`. Every one of the eight packets passes its own CRC, so the duplicate copies of packets 2 and 5 cannot be rejected one by one. Only the CRC32 over the joined stream separates the right six. Inflating that stream gives the first key.

### Record keystream rule

```
ks  = shake_256(b"NR" + struct.pack(">I", n) + prev.encode()).digest(len(c))
rec = zlib.decompress(bytes(x ^ y for x, y in zip(c, ks)))
```

`prev` is the dispatch for record 1, then the previous record's two answers in printed order joined by a newline, so a wrong answer makes the next record fail to inflate.

### 2. Solve the puzzles
Each puzzle JSON states its own rules and answer format. Most kinds are shared with Dead Air Hymn (for example Polyform Foundry, Numbered Shares, Interaction Ghost, Reversible Loom). Kinds only seen here include Affine Transport, Calibration Film, Differential Stream and Transposed Bitplanes. Methods that recur in the solvers: majority votes over permuted copies, RANSAC for integer models with false rows, Berlekamp-Welch style error-correcting interpolation for polynomials with false points, L1 linear programming (`linprog`) for sparse errors, constraint search for tilings and grid puzzles, and a supplied CRC32 or SHA-256 to choose between final candidates.

### Traps
- L+R decodes as DTMF but has no valid pilot. The real data is in L-R.
- All eight packets have valid CRCs. Packets 2 and 5 are duplicated, so use the whole-stream CRC32.
- The tape runs 2.75% slow. Scale both the symbol lengths and the DTMF tone frequencies by that factor before demodulating.
