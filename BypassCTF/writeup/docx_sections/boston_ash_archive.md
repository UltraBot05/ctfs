# Boston Ash Archive
category: Forensics
points: 150
author: jasuskixd
file: Boston_Ash_Archive.sqlite
flag: BYPASS_CTF{c1nd3r5_c4nn07_8ury_7ru7h}
full: writeup/boston_solver/METHOD.md
solver: writeup/boston_solver

## Description
A fire destroyed a FEDRA administrative wing in Boston, leaving behind a storage archive that appeared beyond recovery. Its remaining data contains damaged fragments, competing revisions and references to records that no longer seem to exist. Someone preserved a final account of the incident before the building burned, and the surviving pieces may be enough to reconstruct that account.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The SQLite file is a box inside a box. Each layer's instructions sit in a text row of one of its tables. A RAID rebuild gives a second database, a journal replay gives a third, 32 small puzzles give a token, and the token decrypts a sealed evidence database. That database holds a `DISPATCH-...` key and 20 encrypted batches, each keyed by the answers of the one before. Some clues are deliberate decoys, so we took what most clues agreed on and confirmed it with a hash or CRC.

Run it with `python solve.py Boston_Ash_Archive.sqlite` from `writeup/boston_solver/`. It needs z3-solver and takes about 3 minutes. `layer1.py` is step 1, `layer2.py` is step 2 and `run.py` has the 36 puzzle solvers for step 5. The one part it does not recompute is step 3: we no longer have the script for those 32 puzzles, so it uses the recorded token, and the SHA-256 stored in the file confirms it is right.

### 1. Rebuild the burnt disk
Instructions are in table `volume`. The `field_probe` rows give each station's evaluation point in GF(256) with polynomial 0x11b, `address_probe` gives the line tag `a*stripe + b mod 65521`, and `bus_probe` gives the byte shuffle and XOR mask. We dropped sectors with bad CRCs, unscrambled the rest and rebuilt each stripe from any 8 stations with a Vandermonde solve, keeping the version whose SHA-256 matched. All 234 stripes rebuilt; joined and inflated, they form the second database.

### 2. Replay the journal
Instructions are in table `configuration`. We found the address line again (mod 65521), then for each page started from the full copy and XORed the patches in order until the expected hash appeared. The `page_map` digest confirms the commit. Inflating gives the third database.

### 3. Recover the token
Table `catalog` lists 32 small puzzles with data in `fragments`. Each answer gives a 192-byte block that starts with `RBL7`, ends in a CRC32 and names the next block. XORing the 32 share pieces gives the token:

```
45d7a76f213668f23547840b8f8f473bd12a51839ba4e7f2dcfa395645d51eb0
```

### 4. Open the sealed evidence
Back in the original file, table `sealed_evidence` decrypts with:

```
key = sha256(token as text)
ks  = HMAC-SHA256(key, nonce + u32be(counter))   # nonce 8d243bbad05aa6d478709a39bc4bda17
evidence = zlib.decompress(sealed XOR ks)
```

In `evidence.sqlite`, table `journal` is a parent-linked chain. Starting at the terminal digest and following parents back to zero, then reading the pieces forward, gives `DISPATCH-7F28A63F4593D42F905D8196743FA30CE3D93266E8DAFF88`.

### 5. Decrypt the 20 batches
Table `archive` holds the batches in CRC-tagged parts; parts with a bad CRC are decoys and are dropped.

```
ks    = shake_256(b"BI" + u32be(seq) + previous).digest(len(ct))
batch = zlib.decompress(ct XOR ks)
```

Batch 1 uses the dispatch. Batch N uses all answers of batch N-1 in order, joined by newlines. A batch is a `PLR4` container with several puzzle records; each record's JSON header gives the rules and often an `answer_sha256`.

| Batch | Puzzles | How solved |
|---|---|---|
| 1 | Phase Mesh, Fragment Pool | GF(257) consensus; BLAKE2s chain |
| 2 | Causal Order, Twofold Inventory | z3 with CRC; z3 subset |
| 3 | Scarred Inscription, Lane Permutation | edit distance 2 with CRC; lane de-permutation |
| 4 | Perspective Survey, Unglossed Register | exact homography with RANSAC; prefix-free code |
| 5 | Red Dispatch, Trellis Echo | z3 Optimize; Viterbi |
| 6 | Fragmented Seating, Hidden Dendrite | z3; ultrametric tree |
| 7 | Affine Transport, Composite Register | CBC affine; F257 affine RANSAC |
| 8 | Sheared Codebook, Binary Lattice | Hamming(7,4); GF(2) affine solve |
| 9 | Broken Directory, Factory Interlock | RLE and XOR-delta CRC chain; job-shop makespan |
| 10 | Directory Rollback, Redundant Delta Log | replay XOR journal with checkpoints and rollbacks; per-position mode |
| 11 | Repeated Islands, Sequence Alignment | de Bruijn Eulerian path; edit-distance DP |
| 12 | Drifted Public Clocks, Residue Chronicle | quadratic fit; error-correcting CRT |
| 13 | Differential Stream, Adjacent Powers | framed XOR-delta chain; probe inversion |
| 14 | Sable Grammar, Numbered Shares | morphological decipherment; degree 11 over GF(65537), 9 errors |
| 15 | Carved Record Trail, Anonymous Erasure Rows | marker scan and digest chain; degree 5 over F257 |
| 16 | Masked Parity Volume, Drift Register | learn perm and mask, XOR parity; `gain*t+bias+floor(t/period)` |
| 17 | Rational Refraction, Sealed Cargo | Berlekamp-Welch rational recovery; bin packing |
| 18 | Unwritten Parities, Textile Codec | GF(2) solve of 169 cells; inverse BWT, MTF, RLE |
| 19 | Fractional Press, Stripe Morgue | exact arithmetic decoding; degree 7 over F257 |
| 20 | Final record | decrypts to the flag |

### Traps
- The Reed-Solomon field generator is 3, not 2.
- One batch holds several puzzles. The format says the record "repeat"s, which is easy to miss after the first header.
- Decoy archive rows have bad CRCs. Filter them before joining parts.
- In Sable Grammar, the prefix gives the role, the suffix the number, the verb suffix the tense, and word order rotates per tense.
