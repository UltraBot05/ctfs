# Firefly Darkroom
category: Forensics
points: 150
author: jasuskixd
file: Firefly_Darkroom.bmp
flag: BYPASS_CTF{wh47_7h3_l19h7_l3f7_83h1nd}
full: writeup/Firefly_Darkroom_Writeup.txt
solver: chall/Forensics/Firefly Darkroom/Firefly_Darkroom_Solver.py

## Description
A hidden Firefly laboratory yielded two sets of photographic exposures from shortly before its evacuation. Both appear to depict the same scenes, yet the images differ in orientation, color and certain unexpectedly small details. Someone may have used the second exposure to preserve information that could not safely be written down. The surviving photographs hold enough evidence to investigate what was changed.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The handout is a 576x23 24-bit BMP of 12 paired panels. The header declares 39,798 bytes but the file is 641,826 bytes, and the extra data is an encrypted second BMP. Undoing each panel's rotation, shift and colour change exposes +1/-1 pixel edits that form the decryption token. The second BMP hides a dispatch string that starts a chain of 19 encrypted packets, 18 of which hold two small puzzles each. The last packet holds the flag. Our solver is `Firefly_Darkroom_Solver.py` (in the challenge folder and in full in `writeup/Firefly_Darkroom_Writeup.txt`). It needs NumPy, Pillow and SciPy and runs in about four seconds.

### 1. Read the trailer
At offset 39,798 sits the magic `SNTRAIL1`, then a four-byte little-endian JSON length, the JSON, and the ciphertext. The JSON lists the 12 panels with nine anchor pairs and the readout positions for each, plus the archive nonce and SHA-256. Each panel is a 23x23 reference image, a two-column gap and a 23x23 second exposure.

### 2. Align each pair and read 40 bits
For every panel we tried the eight rotation/reflection combinations and all 23x23 cyclic shifts, and kept the one that matched the nine anchors. Then we tried the six RGB channel permutations. The most common per-channel difference is that channel's additive offset mod 256. After undoing geometry, channel order and offsets, we compared channel `(row+col)%3` at each readout position. A +1 difference is a one and a -1 (255) is a zero. The 40 bits pack MSB-first into five bytes, and the 12 panels give a 60-byte token, written as lowercase hex.

### 3. Decrypt the archive
```
key    = sha256(token_hex.encode()).digest()
stream = HMAC-SHA256(key, nonce || ctr.to_bytes(4,"big")) for ctr = 0,1,2,...
raw    = zlib.decompress(ciphertext XOR stream)
```
The result is a 653,271-byte BMP whose SHA-256 (`e5f1e4e7...0d8ed0`) matches the metadata.

### 4. Read the dispatch
The second image is 256x128, a 128-pixel reference panel next to a suspect panel. In the blue channel, row `y = 4+6r` carries a calibration bit at x=1 (changed or not) and data bits at `x = 3+5c`. Each data bit is XORed with the row's calibration bit. 19 rows of 24 bits give `DISPATCH-90D59F51732F85855AFB79EC7795D639ABC293BECE11DE3D`, whose CRC32 (753699916) matches the `BMF3` control block after the raster.

### 5. Walk the packet chain
After the control block come 19 length-prefixed packets. Packet i (one-based) decrypts as:

```
ks = shake_256(b"SN" + i.to_bytes(4,"big") + prev.encode()).digest(len(ct))
pt = zlib.decompress(ct XOR ks)
```

For packet 1, `prev` is the dispatch. After that it is the two canonical answers of the previous packet joined by one newline, with no trailing newline. Each of packets 1 to 18 holds two HTML articles with the exact rules and JSON observations, so no outside data is needed. A wrong answer makes the next packet fail zlib, so the chain checks itself. Packet 19 is the flag.

| Packet | First record | Second record |
|---|---|---|
| 1 | Fragmented Seating: constraint backtracking | Projection Calc: linear reconstruction with seven bad readings |
| 2 | Calibration Film: undo row shifts, nearest prototype | Composite Register: affine matrix over F257 |
| 3 | Unwritten Parities: GF(2) elimination | Walking Survey: enumerate direction maps and starts |
| 4 | Anonymous Scans: signed axis permutation plus translation vote | Overlapping Export: undo shifts and merge fragments |
| 5 | Meridian Ash: fit datums, intersect range circles | Network Projection: label permutation and adjacency |
| 6 | Relative Datum: chain frame transforms, trilaterate | Rotated Bit Bus: per-bit calibration vote |
| 7 | Mosaic of Salt: edge matching with backtracking | Shifted Scanlines: minimum Hamming over shifts |
| 8 | Interference Spectrum: minimum-cost graph colouring | Scarred Inscription: undo one indel and one substitution, check CRC |
| 9 | Matching Vault: signed channel transforms, match 4 of 5 | Anonymous Landmarks: translation vote |
| 10 | Serpentine Film: reverse odd rows, XOR row mask | Glass Orchard: find fiducial grids, check CRCs |
| 11 | Interaction Ghost: integer regression with one interaction term | Sequence Alignment: cost DP with lexicographic tie-break |
| 12 | Trajectory Forge: bounded velocity/acceleration search | Circular Multiplication: invert circulant matrix mod p |
| 13 | Cold Constellation: complex similarity fit, nearest neighbour | Binary Lattice: GF(2) affine calibration |
| 14 | Phase Mesh: two-hop modular cycle vote | Three-Plane Watermark: XOR of RGB LSBs |
| 15 | Perspective Survey: rational homography fit | Hidden Dendrite: majority heights, cluster merges |
| 16 | Sheared Codebook: bit vote and Hamming(7,4) | Stripe Morgue: polynomial interpolation and CRC |
| 17 | Coupled Placement: branch-and-bound assignment | Transposed Bitplanes: run-length decode, reverse bit permutation |
| 18 | Polyform Foundry: exact cover with anchored pieces | Fracture Plane: interval DP minimum triangulation |

### Traps
- Several records include deliberately corrupted readings (faults, fake fiducials, wrong ranges). The solver uses fixed-seed random sampling and accepts a candidate only when the stated number of bad readings, a hash or a CRC matches.
- The answer strings must be canonical (exact separators and ordering), since they key the next packet.
