# A Photograph for Sarah
category: Forensics
points: 100
author: jasuskixd
file: A_Photograph_for_Sarah.bmp
flag: BYPASS_CTF{4_m3m0ry_7h3_w0rld_c4nn07_3r453}
full: writeup/sarah photo WRITEUP.txt

## Description
Among the belongings left behind in an abandoned house, Joel finds a contact sheet with paired photographs. Several of the exposures look distorted, while others have tiny differences that seem deliberate. Someone used the surviving image record to preserve a message that could not safely be written on paper.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The BMP is a 312x19 24-bit image that should be 17,838 bytes, but the file is 715,774 bytes. The extra data is a `PHOT4` block with JSON: instructions for reading a token out of the pixels, and a notebook of 21 encrypted pages. The pixel token opens page 1, each page's answer opens the next, and page 21 is the flag. Everything was solved with the Python standard library. The shared helper `lib.py` (page decryption and a small BMP reader) is printed in `writeup/sarah photo WRITEUP.txt`.

### 1. Find the appended block
At offset 17,838, right after the declared image, sit the magic `PHOT4\x00`, a four-byte little-endian length and JSON with the keys `layout`, `geometry`, `exposure`, `readout`, `panels` and `notebook`.

### 2. Read the token from the pixels
The image is 8 grayscale panel pairs, each 19 (reference) + 1 (gap) + 19 (negative) columns, which is exactly 312. Each negative is its reference with coordinates scrambled by an invertible affine map mod 19 and brightness mapped as `(scale*value + offset) mod 251`. The calibration points are unchanged pixels, so we brute-forced the coordinate map (19^3 options each for x and y) and the brightness map (scale 1..250, offset 0..250) until they all fit. At each readout cell, a restored value of reference +1 is bit 1 and -1 is bit 0. The bits, MSB-first across all panels, give an 80-character hex token starting `77a4226f`.

### 3. Decrypt a page
The notebook's `rule` field gives the scheme:

```
key       = SHA256(previous_answer_utf8 + bytes.fromhex(salt))
keystream = HMAC_SHA256(key, u16be(n) + u32be(ctr)), ctr = 0,1,2,...
plaintext = zlib_inflate(base64(body) XOR keystream)
check       SHA256(plaintext) == page["sha256"]
```

For page 1, `previous_answer` is the token. Each page's JSON has a `description`, `evidence` and usually an `answer_sha256`, so a stage can be checked before moving on.

### 4. Solve the 20 notes
| Note | Puzzle | How we solved it |
|---|---|---|
| 1 | Calibration lattices in 4 BMP pairs | Pick the fiducial grid that decodes a CRC-valid frame, join the 3 real parts |
| 2 | Star plate registration | Seed a similarity transform from two fiducials, refine with ICP until 42 stars match |
| 3 | Two instruments, one model | RANSAC on A, keep the model that fits A's minority and B's majority |
| 4 | 7x7 photo mural | Edge matching, dark edges face outward, anchor tile fixes rotation, backtrack |
| 5 | GF(2) affine codec | RANSAC per output bit over GF(2), invert the 20x20 map |
| 6 | 3-D survey frames and beacon | 48 signed permutations x 3 scales per frame, trilaterate |
| 7 | Reed-Solomon rack | Degree-7 polynomials over GF(257), drop the 2 corrupt shards per group |
| 8 | Detector grid | RANSAC with modular elimination, keep the grid satisfying 53 projections |
| 9 | Regression with one interaction | Try all 15 feature pairs, RANSAC 8 unknowns, 14 bad rows |
| 10 | Two registries | Per-channel transform from calibration, match on 4 of 5 channels |
| 11 | Instrument placement | Branch and bound on the quadratic assignment, optimum 7073 |
| 12 | 3-D point clouds | Vote the translation over 48 axis maps, 21 votes win |
| 13 | Boustrophedon pixel rows | XOR with mask^17, reverse odd rows, map through `alphabet`, pick `indices` |
| 14 | Calibration film (PPM) | Undo row shifts, snap red to nearest prototype, read 48 bytes at offset 256 |
| 15 | Scanline triplets | Shift with exactly 15 differences, symbol = shift - 1 |
| 16 | LSB parity raster | Bit = (R^G^B)&1 at 384 fiducials |
| 17 | Ultrametric tree | Majority of 7 replicates, union-find merges by height |
| 18 | Polyomino exact cover | Algorithm X with anchored placements |
| 19 | Phase mesh over Z257 | Vote each node's phase over two-hop paths, 260 bad edges |
| 20 | Damaged inscriptions | Undo the insertion, search one substitution, CRC32, edit distance 2 or less to all 9 copies |

### 5. Read the flag
Note 20's answer (the 12 restored originals joined) decrypts page 21, which is the flag in plain text.

### Traps
- Note 6: the maths was right but the answer was not. "Corrupted range IDs" means all 18 stations that do not describe the true beacon, not just the 3 altered ones. We found it by trying format variants against page 7's decrypt.
- Note 13: the values are 0..31, not ASCII. The `alphabet` and `indices` fields hold the mapping, and the description does not mention them. Dump every JSON key.
- Note 18: the coordinate format was found the same way. Sort by second index then first, and print `first.second`.
- Note 3: the majority model in instrument A is a decoy, as the description warns.
