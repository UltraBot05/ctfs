# Winter Protocol
category: Miscellaneous
points: 200
author: jasuskixd
file: Winter_Protocol.txt
flag: BYPASS_CTF{winter_protocol_ab5a310c75cfd31b3c68c296e79018fb}
full: writeup/Winter_Protocol_Writeup.txt
solver: chall/Miscellaneous/Winter Protocol/winter_protocol_solver.py

## Description
An isolated settlement prepared a last evacuation plan before a brutal winter. Only a fragmented computational register survived.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
Line 1 of the file is a JSON header with a layered graph and the encryption rules. Every later line is `seq|Base85 ciphertext`. Solving the graph gives a dispatch string that decrypts record 1. Records 1 to 54 each hold two puzzles, and the two answers decrypt the next record. Record 55 is the flag. The complete solver is at the end of `writeup/Winter_Protocol_Writeup.txt`, and we keep the same script as `chall/Miscellaneous/Winter Protocol/winter_protocol_solver.py` (NumPy, SciPy, Pillow): `python winter_protocol_solver.py Winter_Protocol.txt`.

### 1. Recover the dispatch
Start at node 0, take exactly one edge per layer, and maximise total reward with total cost at most 228. Edges are `[prev, dest, cost, reward]`. Ties go to the lexicographically smallest list of destination nodes. We ran a DP over states (node, cost spent), keeping the best reward and, on equal reward, the smaller path. That is safe because both paths have the same future. Then read the glyph of each destination node in its layer.

```
k = (b, cost + c); v = (reward + r, path + (b,))
if k not in nd or (-v[0], v[1]) < (-nd[k][0], nd[k][1]): nd[k] = v
```

Result: `DISPATCH-F9079D285EC075D731C6DBD159CC7C484DFD95E70E09F47C`, cost 228, reward 9611.

### 2. Decrypt a record
For record n, Base85-decode the body, XOR with SHAKE256 of the seed below (same length), and zlib-inflate.

```
seed = b"WP" + n.to_bytes(4, "big") + previous.encode("utf-8")
```

For record 1, `previous` is the dispatch. After that it is the two case answers joined by exactly one newline, with no trailing newline. Each record is JSON with a `cases` array. Some observations carry an `answer_sha256`, which confirms the exact answer string.

### 3. Example: Carry Cipher
Record 1, case 1 is a modular affine map with a running state: `y = (a*x + b + s) mod p` and `s_next = (3*s + 5*x + y) mod p`. Two probes with different first inputs give `a` and `b + s`. The second sample of a probe gives the start state `s`, and so `b`. Invert with `a^-1` step by step, updating the state. The answer is `MARP39VW9TUX8DFFJR859L5GMK6B9V3R`, and it matches the supplied hash. Case 2, Mosaic of Salt, is an image puzzle whose images are embedded as Base64 inside the JSON.

### 4. The 54 records
Our solver has one function per case family and dispatches on the case title. The families cover modular arithmetic, linear algebra over Z, GF(2) and GF(p), graph algorithms, constrained optimisation, image analysis, signal processing, coding theory and combinatorial search. Several titles repeat late in the chain with new data (for example Road Time Audit, Cipher Cages, Prism Matrix), so one correct function covers every occurrence. The order of cases in our verified run:

| Record | Case 1 | Case 2 |
|---|---|---|
| 1 | Carry Cipher | Mosaic of Salt: Damaged Tesserae |
| 2 | Road Time Audit | Network Projection |
| 3 | Quiet Carrier: Overlapping Frames | Factory Interlock |
| 4 | Adjacent Powers | Mixed Radix |
| 5 | Black Pendulum: Phantom Clock | State Echo |
| 6 | Sealed Cargo | Violet Transit: Curfew Network |
| 7 | Walking Survey | Differential Stream |
| 8 | Residue Chronicle | Interference Spectrum |
| 9 | Glass Orchard: False Plates | Weighted Syntax |
| 10 | Numbered Shares | Two Half-Rounds |
| 11 | Prism Matrix | Orphan Recurrence |
| 12 | Matching Vault | Oblique Datum |
| 13 | Projection Calc | Sequence Alignment |
| 14 | Unglossed Register | Phantom Choir: Detuned Pilot |
| 15 | Sable Grammar: Fractured Dialects | Twofold Inventory |
| 16 | Rotated Bit Bus | Causal Order |
| 17 | Reordered Alphabet | Reservoir Relay |
| 18 | Signed Road Register | Phase Mesh |
| 19 | Spectrum Card | Cold Constellation: Twin Plates |
| 20 | Fragmented Seating | Mutual Preference |
| 21 | Archive of Echoes: Broken Directory | Sparse Quadratic Instrument |
| 22 | Perspective Survey | Fracture Plane |
| 23 | Resonance Kernel | Balanced Severance |
| 24 | Ghost Instrument: Coupled Sensors | Line of Sight |
| 25 | Circular Bloom: Repeated Islands | Feedback Alphabet |
| 26 | Locked Circuit: Clockwork Labyrinth | Ivory Mosaic: Missing Runs |
| 27 | Erased Stripes | Projective Alphabet |
| 28 | Cipher Cages | Lane Permutation |
| 29 | Feedback Cell | Serpentine Film |
| 30 | Interaction Ghost | Congruence Matrix |
| 31 | Meridian Ash: Broken Datum | Blackout Timetable |
| 32 | Threefold Budget | Unwritten Parities |
| 33 | State Bus | Stripe Morgue |
| 34 | Trajectory Forge | Residue Mirror |
| 35 | Relative Datum | Polyform Foundry |
| 36 | Fractional Press | Root Register |
| 37 | Exponent Ledger | Drift Register |
| 38 | Split Codeword | Hidden Dendrite |
| 39 | Anonymous Scans | Scarred Inscription |
| 40 | Trellis Echo | Circular Multiplication |
| 41 | Drifted Public Clocks | Composite Register |
| 42 | Triangular Function | Serial Operators |
| 43 | Anisotropic Survey | Coupled Placement |
| 44 | Subset Transcript | Latent Channel |
| 45 | Overlapping Export | Single-Pass Itinerary |
| 46 | Red Dispatch: Shared Rig | Copper Ledger: Split Settlement |
| 47 | Column Cipher | Last Logbook: Anonymous Media |
| 48 | Road Time Audit | Subset Transcript |
| 49 | Unwritten Parities | Projection Calc |
| 50 | Cipher Cages | Feedback Cell |
| 51 | Prism Matrix | Violet Transit: Curfew Network |
| 52 | Weighted Syntax | State Bus |
| 53 | Triangular Function | Oblique Datum |
| 54 | Copper Ledger: Split Settlement | Blackout Timetable |

Record 55 decrypts to the flag.

### Traps
- Answer formatting is part of the key. Case order, separators and the single newline between the two answers must be exact, or the whole SHAKE256 stream changes.
- Some cases use seeded random sampling or numerical fitting to reject corrupted observations. Use the supplied answer hashes to confirm the result before moving on.
