# Boston Ash Archive — solved (method)

Flag: `BYPASS_CTF{c1nd3r5_c4nn07_8ury_7ru7h}`
Deliverable: `chall/Forensics/Boston Ash Archive/Boston_Ash_Archive.sqlite`
Solver: `run.py` (36 solvers; `python -X utf8 -u run.py`, resumes from `cache/`).

## Outer shell (Layers 1-4)

- L1 RAID / Reed-Solomon: GF(256)/0x11b Vandermonde rebuild (generator 3, not 2), 234/234 stripes, inflate.
- L2 journal replay: named revisions + page_map digest commit.
- L3 token: recovered and verified transitively via evidence decrypt.
- L4 sealed evidence: HMAC-SHA256 keystream (key = SHA256(token), nonce 8d243b...), zlib -> evidence.sqlite. Dispatch reconstructed from journal. archive table = 20 batches in CRC-tagged parts (decoy rows with bad CRC dropped).

## 20 batches (each batch's answers SHAKE256-key the next; most carry CRC/SHA self-checks)

1. Phase Mesh (GF257 consensus) · Fragment Pool (BLAKE2s chain)
2. Causal Order (z3+CRC) · Twofold Inventory (z3 subset)
3. Scarred Inscription (edit-dist-2 + CRC) · Lane Permutation
4. Perspective Survey (Fraction homography RANSAC) · Unglossed Register (prefix-free code)
5. Red Dispatch (z3 Optimize) · Trellis Echo (Viterbi)
6. Fragmented Seating (z3) · Hidden Dendrite (ultrametric)
7. Affine Transport (CBC affine) · Composite Register (F257 affine RANSAC)
8. Sheared Codebook (Hamming 7,4) · Binary Lattice (GF(2) affine)
9. Broken Directory (RLE/XOR-delta CRC chain) · Factory Interlock (job-shop makespan)
10. Directory Rollback · Redundant Delta Log (per-position mode)
11. Repeated Islands (de Bruijn Eulerian) · Sequence Alignment (edit-dist DP)
12. Drifted Public Clocks (quadratic fit) · Residue Chronicle (error-correcting CRT)
13. Differential Stream (framed XOR-delta chain) · Adjacent Powers
14. Sable Grammar (morphological decipherment: prefix=role, suffix=number, verb suffix=tense, word-order rotation per tense) · Numbered Shares (degree-11 poly over GF(65537), 9 errors, RANSAC)
15. Carved Record Trail (marker-scan + digest chain) · Anonymous Erasure Rows (degree-5 F257, lane calibration)
16. Masked Parity Volume (learn perm+mask, recover erasure via XOR parity) · Drift Register (gain*t+bias+floor(t/period), brute+mode, invert events)
17. Rational Refraction (Berlekamp-Welch rational recovery, 12 faults: P=N*E, Q=D*E, divide by gcd) · Sealed Cargo (bin packing + incompatibility, min bins then lex-min)
18. Unwritten Parities (GF(2) solve, 169 cells, CRC32) · Textile Codec (inverse-BWT with lost primary index via CRC search + MTF with witness-voted table + RLE, block-CRC chain, archive hash)
19. Fractional Press (arithmetic decoding, exact Fractions, tag = hex/2^812) · Stripe Morgue (per-column degree-7 over F257, 2 corrupt shards via RANSAC + 1 erasure/group, frame CRC32)
20. Final record decrypt -> flag.
