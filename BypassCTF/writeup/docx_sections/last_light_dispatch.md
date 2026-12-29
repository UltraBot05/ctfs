# Last Light Dispatch
category: Forensics
points: 200
author: jasuskixd
file: Last_Light_Dispatch.pcap
flag: BYPASS_CTF{last_light_dispatch_bc8fe783552f2afacf5b184c5fdb749d}
full: writeup/Last_Light_Dispatch_Writeup.txt
solver: chall/Forensics/Last Light Dispatch/last_light_dispatch_solver.py

## Description
The final exchange between two quarantine-zone relay stations was recovered from a damaged field recorder. Neither station answered again.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The PCAP holds fragmented UDP datagrams carrying a custom protocol. Reassembling them gives a control message, a compressed initial dispatch and 55 encrypted archive pages. Each page is keyed by the answers to the two puzzles on the page before it, so the whole thing is a 54-step chain of self-checking puzzles. Page 55 is the flag. Our solver is `last_light_dispatch_solver.py` (in the challenge folder and in full in `writeup/Last_Light_Dispatch_Writeup.txt`). It needs NumPy, Pillow and SymPy.

### 1. Reassemble the IPv4 fragments
The capture is Ethernet/IPv4. We grouped fragments by source IP, destination IP, protocol and IP ID. The fragment offset is in units of eight bytes, and a datagram counts only when the pieces are contiguous and the last fragment (more-fragments bit clear) is present. After stripping the UDP header, the payload starts with a four-byte magic:

- `LDC3`: one control message (JSON) with the transport and encryption spec and the anchor SHA-256.
- `LDP3`: 8 datagrams with the initial dispatch.
- `LDA3`: 2009 datagrams with archive pages.
- `FILL`: 35 datagrams of padding, ignored.

### 2. Parse and validate records
LDP3 and LDA3 records share one layout: magic (4), sequence (2), part index (2), total parts (2), payload length (2), payload, then a big-endian CRC32 of everything before it. All integers are big-endian. 108 records failed the CRC or length check and were dropped. We removed identical duplicates but kept conflicting CRC-valid copies of a part, since the CRC alone does not tell which one is genuine.

### 3. Recover the initial dispatch
We tried every combination of the LDP3 part alternatives in part order and kept the one whose compressed bytes match the anchor SHA-256 `2b7ae656...7b250cb4` from the control message. It inflates to:

```
DISPATCH-D8CB3FBE116CBED3C87543FE3C9C0D44580C54298F89AC54
```

### 4. Unseal each page
For page i, the key is ASCII `LL`, the page number as a four-byte big-endian integer, and the previous answer in UTF-8:

```python
key  = b"LL" + struct.pack(">I", i) + previous.encode()
mask = hashlib.shake_256(key).digest(len(ciphertext))
plain = zlib.decompress(bytes(x ^ y for x, y in zip(ciphertext, mask)))
```

For page 1, `previous` is the dispatch. Pages 1 to 54 start with `LNP3`, followed by two records, each a four-byte little-endian length and a JSON document with the rules and observations. The key for the next page is the canonical answer of the first record, one LF, then the canonical answer of the second, with no trailing LF. Where a page still has conflicting part copies, only the right combination decrypts and parses, so wrong alternatives drop out the same way.

### 5. Solve the 108 records
Each record states its own rules, and the solver dispatches on the record name. 54 pages hold 108 record instances of 94 kinds, and some kinds repeat on later pages. A few solvers (Sealed Cargo, Coupled Placement, Violet Transit, Polyform Foundry and others) were reused from our Ashen and Clockwork puzzle solvers. The table groups the records by method, with page numbers in brackets. A wrong answer makes the next page fail zlib, so every stage checks itself.

| Method | Records (page) |
|---|---|
| Linear algebra over GF(2) or mod p | Unwritten Parities (6), Circular Multiplication (10), Congruence Matrix (16, 53), Nonlinear Parity (29), Triangular Function (31), Anonymous Erasure Rows (33), Composite Register (34), Binary Lattice (39), Projective Alphabet (39, 49), Feedback Cell (41) |
| Berlekamp-Welch decoding with faulty points | Numbered Shares (11), Parity Cathedral (12, sum and product then a modular square root), Rational Refraction (13), Stripe Morgue (38) |
| Random-subset (RANSAC) fits that reject bad rows | Projection Calc (4), Resonance Kernel (5), Frozen Recurrence (12), Perspective Survey (15), Prism Matrix (16), Ghost Instrument (19, 50), Signed Road Register (22), Interaction Ghost (23, 52), Network Projection (29) |
| Coordinate transform votes and trilateration | Meridian Ash (3), Relative Datum (23), Anonymous Scans (46) |
| Bit order, polarity and error-correcting codes | Masked Parity Volume (1), Trellis Echo (19, 49, Viterbi), Sheared Codebook (20, Hamming(7,4)), Rotated Bit Bus (27), Reversible Loom (31), Eight-Lane Stegogram (44), Two Half-Rounds (47) |
| Emulate or invert a small machine | Clockwork Oracle (5), Packed Oracle (14), Exponent Ledger (14), State Echo (17), Postfix Scriptorium (18, operator permutation), State Bus (30), Adjacent Powers (32, 54) |
| Search and optimisation | Fragmented Seating (2), Interference Spectrum (2), Mosaic of Salt (8), Coupled Placement (9, 53), Violet Transit (10), Polyform Foundry (11, exact cover), Mutual Preference (13), Red Dispatch (20), Factory Interlock (25), Causal Order (27), Balanced Severance (33), Subset Transcript (37, meet in the middle), Ivory Mosaic (41, nonogram), Twofold Inventory (46), Threefold Budget (47) |
| Dynamic programming | Latent Channel (1, Viterbi), Sequence Alignment (26), Single-Pass Itinerary (26, bitmask DP), Weighted Syntax (44, grammar parse) |
| Audio and FFT decoding | Phantom Choir (24), Quiet Carrier (32), Spectrum Card (40), Quadrature Watermark (40) |
| Fragment and container recovery checked by CRC or SHA-256 | Broken Telegraph (3), Glass Orchard (4), Sealed Cargo (6, 51), Overlapping Export (9), Scarred Inscription (15), Fragment Pool (21, 52), Serpentine Film (22, 48), Carved Record Trail (24), Redundant Delta Log (25), Textile Codec (28), Last Logbook (34, 50), Archive of Echoes (42) |
| Clock calibration and motion | Blackout Timetable (7), Drift Register (8), Black Pendulum (36), Trajectory Forge (38), Copper Ledger (42, 54), Drifted Public Clocks (45) |
| Number theory | Residue Chronicle (7, CRT), Field of Mirrors (18, vote the prime), Residue Mirror (35, CRT), Mixed Radix (37) |
| Codebooks and languages | Feedback Alphabet (17), Column Cipher (28), Sable Grammar (35), Unglossed Register (43, 51), Fractional Press (45, arithmetic decoding) |
| Graphs and trees | Hidden Dendrite (21), Matching Vault (30), Circular Bloom (36, k-mer assembly), Phase Mesh (43, 48) |

### 6. Read the flag
Page 55 decrypts with the page 54 answers and inflates to plain UTF-8, which is the flag.

### Traps
- Conflicting CRC-valid copies of the same part exist. Keep all of them and let the anchor hash (for the dispatch) or zlib (for pages) pick the right combination.
- The answers must be byte-exact and canonical. In Last Logbook, duplicate matches have to be removed before joining.
- Fragments without a final piece or with gaps must be dropped, or the reassembled payloads fail their CRC.
