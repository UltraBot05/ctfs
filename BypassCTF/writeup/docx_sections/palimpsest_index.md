# Palimpsest Index
category: Forensics
points: 250
author: jasuskixd
file: Palimpsest_Index.img
flag: BYPASS_CTF{palimpsest_index_3728eedc6adafdd0ff6359cb547e105e}

## Description
A recovered FEDRA archive holds the last surviving account of a quarantine zone's mysterious collapse.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The image is 4,599 sectors of 512 bytes. A hash-chained history, written over several times (the "palimpsest"), hides a `DISPATCH-...` key. That key opens the first of 61 encrypted streams. Streams 1 to 60 hold two puzzles each (120 puzzles of 75 types), each stream keyed by the previous stream's answers, and stream 61 is the flag. The write-up `writeup/teammate/Palimpsest_Index.txt` is also the full solver: run it as Python next to the image (needs numpy, scipy, sympy, pillow, z3-solver). It recomputes every answer from the image.

### 1. Read sector 0
Sector 0 starts with `PALM2\0`, then a 32-byte SHA-256 (the newest history digest), then plain-text notes describing the record types. All integers are big-endian.

| Tag | Fields |
|---|---|
| CLK2 | medium, reference clock, local clock |
| HIX2 | seq, tick, id, prev digest, digest |
| PLF2 | medium, local clock, 16-byte fragment |
| PLX4 | stream, part, part count, size, data, CRC32 (not in the notes) |

### 2. Rebuild the history chain
Each medium has its own clock offset: the most common `local - reference` over its CLK2 records. For each HIX2 candidate, pair PLF2 fragments from both media near its tick and keep the pair that satisfies:

```
payload = (A || B) XOR prev
sha256(seq | tick | id | prev | payload) == digest
```

There are 120 HIX2 sectors for a 24-entry chain, so we walked backwards from the digest in sector 0 until the all-zero digest. That leaves 24 entries.

### 3. Get the dispatch
21 entries start with `N` and are notes we did not need. The three entries starting with `D` have the form `D, index, size, data`. Joined in index order and zlib-decompressed, they give the `DISPATCH-...` string.

### 4. Decrypt the streams
PLX4 sectors with a valid CRC32 reassemble into 61 numbered streams. Each stream decrypts as:

```
pad  = shake_256(b"PI" + u32be(n) + previous).digest(len(ct))
data = zlib.decompress(ct XOR pad)
```

For stream 1, `previous` is the dispatch. For stream n, it is the two answers of stream n-1 joined by a newline. The prefix `PI` is not written anywhere in the image. We found it by trying short prefixes until stream 1 produced a valid zlib header and decompressed.

### 5. Solve the 120 puzzles
Streams 1 to 60 are `PLR4` containers: a JSON header with the rules and canonical answer format, plus named data files, repeated for each puzzle. There are 75 puzzle types, and many repeat across streams (for example Affine Transport in streams 8 and 40, Binary Lattice in 11 and 50). The solver has one function per type, keyed by the record name. A wrong answer cannot pass unnoticed, because the next stream then fails to decrypt.

| Stream | Puzzle A | Puzzle B |
|---|---|---|
| 1 | Trajectory Forge | Column Cipher |
| 2 | State Bus | Serpentine Film |
| 3 | Balanced Severance | Sealed Cargo |
| 4 | Stripe Morgue | Sable Grammar: Fractured Dialects |
| 5 | Latent Channel | Fractional Press |
| 6 | Glass Orchard: False Plates | Broken Telegraph: Lost Codebook |
| 7 | Transposed Bitplanes | Weighted Syntax |
| 8 | Affine Transport | Mosaic of Salt: Damaged Tesserae |
| 9 | Violet Transit: Curfew Network | Matching Vault |
| 10 | Mutual Preference | Fragmented Seating |
| 11 | Binary Lattice | Coupled Placement |
| 12 | Subset Transcript | Reordered Alphabet |
| 13 | Numbered Shares | Mixed Radix |
| 14 | Unglossed Register | Erased Stripes |
| 15 | Overlapping Export | Residue Mirror |
| 16 | Hidden Dendrite | Threefold Budget |
| 17 | Rotated Bit Bus | Twofold Inventory |
| 18 | Ivory Mosaic: Missing Runs | Sheared Codebook |
| 19 | Circular Bloom: Repeated Islands | Unwritten Parities |
| 20 | Factory Interlock | State Echo |
| 21 | Ghost Instrument: Coupled Sensors | Last Logbook: Anonymous Media |
| 22 | Interaction Ghost | Signed Road Register |
| 23 | Field of Mirrors | Lane Permutation |
| 24 | Calibration Film | Causal Order |
| 25 | Perspective Survey | Projection Calc |
| 26 | Sequence Alignment | Differential Stream |
| 27 | Nonlinear Parity | Congruence Matrix |
| 28 | Interference Spectrum | Archive of Echoes: Broken Directory |
| 29 | Relative Datum | Network Projection |
| 30 | Composite Register | Circular Multiplication |
| 31 | Meridian Ash: Broken Datum | Textile Codec |
| 32 | Single-Pass Itinerary | Drifted Public Clocks |
| 33 | Residue Chronicle | Drift Register |
| 34 | Scarred Inscription | Red Dispatch: Shared Rig |
| 35 | Prism Matrix | Adjacent Powers |
| 36 | Phase Mesh | Anonymous Scans |
| 37 | Polyform Foundry | Blackout Timetable |
| 38 | Copper Ledger: Split Settlement | Causal Order |
| 39 | Blackout Timetable | Signed Road Register |
| 40 | Affine Transport | Circular Bloom: Repeated Islands |
| 41 | Twofold Inventory | Lane Permutation |
| 42 | Factory Interlock | Projection Calc |
| 43 | Fractional Press | Trajectory Forge |
| 44 | Textile Codec | Anonymous Scans |
| 45 | Adjacent Powers | Serpentine Film |
| 46 | Relative Datum | Threefold Budget |
| 47 | Glass Orchard: False Plates | Sheared Codebook |
| 48 | Coupled Placement | Composite Register |
| 49 | Phase Mesh | Mosaic of Salt: Damaged Tesserae |
| 50 | Binary Lattice | Sequence Alignment |
| 51 | Calibration Film | Ivory Mosaic: Missing Runs |
| 52 | Sable Grammar: Fractured Dialects | Meridian Ash: Broken Datum |
| 53 | Numbered Shares | Latent Channel |
| 54 | Interaction Ghost | Copper Ledger: Split Settlement |
| 55 | Unglossed Register | Weighted Syntax |
| 56 | Hidden Dendrite | Differential Stream |
| 57 | Red Dispatch: Shared Rig | Column Cipher |
| 58 | Rotated Bit Bus | Single-Pass Itinerary |
| 59 | Network Projection | Matching Vault |
| 60 | Violet Transit: Curfew Network | Nonlinear Parity |
| 61 | flag | |

Stream 61 is not a container; it decompresses straight to the flag.

### Traps
- The domain prefix `PI` for the SHAKE256 keystream is not stated. It had to be brute-forced against the zlib header of stream 1.
- PLX4 is not described in the sector 0 notes. Find it by scanning sector tags.
- There are 120 HIX2 sectors for 24 real entries. Walk back from the sector 0 digest, never forward.
