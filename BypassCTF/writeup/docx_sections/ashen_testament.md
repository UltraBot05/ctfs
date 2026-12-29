# Ashen Testament
category: Forensics
points: 200
author: jasuskixd
file: Ashen_Testament.img
flag: BYPASS_CTF{ashen_testament_f2bb92ca22d2d6683f745cf3da6b7e86}
full: writeup/Ashen Testament - reproducible recovery.txt
solver: chall/Forensics/Ashen Testament/ashen_solver.py

## Description
The last surviving storage volume from a burned FEDRA records office has been pulled from the rubble. Its final account was never filed.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The 2,319,360-byte image is read as raw 512-byte sectors. Typed sectors (`ASHN2`, `CLK2`, `HIX2`, `PLF2`, `PLX4`) are scattered through it. A hash-chained history, split across two media with skewed clocks, decompresses to the initial round key. That key opens the first of 55 encrypted streams. Streams 1 to 54 each hold two puzzle records whose answers key the next stream, and stream 55 is the flag. Our solver is `ashen_solver.py` in the challenge folder, run next to the image and `.ashen_placement.cjs`. It needs NumPy, SciPy, SymPy, Pillow, z3-solver and Node.js (for one branch-and-bound search). Some rounds take a while. Working notes and per-layer scripts are in `writeup/ashen_wip/`.

### 1. Classify the sectors
We split the image into 512-byte sectors and sorted them by their four-byte magic. Sector 0 is the `ASHN2` header, which describes the record types and holds the terminal history digest at bytes 6 to 38.

| Magic | Contents |
|---|---|
| `CLK2` | medium byte, then reference tick and local tick (big-endian u32) |
| `PLF2` | medium byte, local tick, 16-byte fragment |
| `HIX2` | history header: sequence, tick, previous digest, own digest |
| `PLX4` | transport part: stream, part, count, size, payload, CRC32 |

### 2. Calibrate the two clocks
Each medium's clock offset is the most common `local - reference` difference over its `CLK2` sectors. Without it the fragments cannot be matched to their headers.

### 3. Walk the history back from the terminal digest
For each `HIX2` candidate we collected `PLF2` fragments from medium 0 and medium 1 whose corrected tick is within 5 of the header tick. We tried both orders of each pair, XORed the 32 bytes with the previous digest, and kept the one that hashes correctly:

```python
payload = bytes(x ^ y for x, y in zip(a + b, prev))
ok = sha256(h[:46] + payload).digest() == digest
```

Starting from the terminal digest in sector 0, we followed `prev` links down to the all-zero digest. Each step has to be unique, so decoy headers drop out.

### 4. Recover the round key
The payloads of type `D` carry an index, a length and data. Sorting by index, joining and zlib-inflating gives:

```
DISPATCH-84FB9CCE9CC18DAB6F7C19E1EE1869C4F111ABEA6723CC54
```

### 5. Reassemble and decrypt the streams
`PLX4` parts are grouped by stream number after their CRC32 check and joined in part order. Stream i decrypts as:

```python
pad = shake_256(b"AT" + struct.pack(">I", i) + previous.encode()).digest(len(raw))
data = zlib.decompress(raw XOR pad)
```

For stream 1, `previous` is the dispatch. Streams 1 to 54 inflate to a `PLR4` container: repeated records of a big-endian spec length and member count, the JSON spec (record name and rules), then named member files (JSON, images, audio). The two canonical answers, joined by one newline in record order, are the key for the next stream.

### 6. Solve the records
The solver has functions for 94 record types and dispatches on the record name. The same families appear in Last Light Dispatch. Our sources do not list which records sit in which stream, so the table shows a sample of record types and their methods.

| Record | How the solver handles it |
|---|---|
| Fragmented Seating | Seating constraints as a z3 model with distinct integer slots |
| Unwritten Parities | Gaussian elimination over GF(2), CRC32 check |
| Binary Lattice | Random-subset GF(2) solve per output bit, then invert the affine map |
| Composite Register | Random-subset affine fit mod p allowing 5 bad probes, then solve for the target |
| Numbered Shares | Recover x from two position fields, then Berlekamp-Welch with 9 errors |
| Phase Mesh | Vote each node's phase over two-hop paths from the anchor |
| Sheared Codebook | Try bit permutations and polarities, Hamming(7,4) correction, CRC32 |
| Polyform Foundry | Exact cover search over anchored piece placements |
| Sequence Alignment | Edit-cost DP with D/I/M path |
| Weighted Syntax | Memoised minimum-cost grammar parse |
| Phantom Choir, Spectrum Card | Read the WAV members and decode tones with an FFT |
| Coupled Placement | Branch and bound in `.ashen_placement.cjs` (Node.js), which also checks the optimum is unique |

A wrong answer makes the next stream fail zlib or `PLR4` parsing, so every round checks the one before. Many records also carry their own CRC32 or SHA-256.

### 7. Read the flag
Stream 55 decrypts with the stream 54 answers and inflates directly to the flag, with no `PLR4` header.

### Traps
- Reversible Loom: the reported rotation must be 8, the inverse of the 39-position rotation the calibration search finds on the 47-bit rows. Reporting 39 fails to unlock stream 6.
- Each fragment pair has to be tried in both media orders. Only one order matches the history digest.
