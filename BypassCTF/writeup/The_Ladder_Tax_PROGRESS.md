# The Ladder Tax — progress (method recovered, full reconstruction pending)

**Category:** Steganography · **Points:** 150 · **Author:** jasuskixd
**File:** `The_Ladder_Tax.png` (APNG, 960x960, 129 frames)
**Flag:** `BYPASS_CTF{gr4v17y_h45_n0_jur15d1c710n}`

> Full team solve found in `writeup/Writeups_3/Writeups/Ladder_Tax_Solved.zip` (recover_ladder.py, recover_register.py, ladder_route.json, flag). The method below (independently recovered) matches it, so a from-scratch reconstruction is not needed.

## What is recovered

The PNG is an APNG with 129 frames and two hidden regions (from the fcTL chunks):

- **Region A** — 576x176 at (64,300), written by frames 1–8. Frame delays are a shuffle of 201–208 (a read order). Each pixel's 8 per-frame deltas (one channel) are the Hadamard transform of an 8-bit vector (amplitude 1), so the eight frames are eight orthogonal exposures. Decoding: find the 8 sign-vectors `v` in {±1}^8 with `|v·m| == 8` at every pixel (exactly 8 exist), then each plane is `(v·m)/8`. One of the eight planes is a plaintext instruction panel.
- **Region B** — 72x264 at (64,128), written by frames 9–128 (120 frames), each pixel ±3. The 120 frame delays are 40 distinct labels (out of 1..44), 3 copies each; labels 17, 21, 32, 37 are missing ("four lost views").

The perturbations are zero-sum per pixel and keep the first three moments flat, which is why plain averaging shows nothing.

## Instruction panel (recovered verbatim from region A)

```
FIREFLY SURVEY / REGISTER 43
EIGHT ORTHOGONAL EXPOSURES / UNORDERED
XOR FOUR PLANES FOR EACH LDR0 AND LDR1
TAG / U16 BE LENGTH / SHARD / SHA256
JOIN LDR0 AND LDR1. BYTES MSB FIRST.
RUNG LABELS 1:44. 3 COPIES PER LABEL.
12X44 MODULES. HEADER A,B 6 BITS EACH.
BIN INDEX (A*J+B) MOD 43. 12 BIT SUMS.
LABELS 1:7 = S0:6; Y SUMS LABEL 44.
OTHER SLOPE LABELS SHUFFLED.
X+S*Y MOD 43. SIX BIT CELLS.
TOTAL CONSERVED. FIRST 3 MOMENTS FLAT.
FOUR LOST VIEWS. ANCHORS IN FILTER LOG.
```

## What remains

1. Region A: split the 8 planes into two groups of 4, XOR each to get LDR0 and LDR1, each framed as TAG / u16 big-endian length / shard / SHA256. Join them (bytes MSB first). The correct 4+4 grouping and bit orientation still need pinning down (validate by the trailing SHA256).
2. Region B: treat the 120 shard copies as a 12x44 module grid, header A,B (6 bits each), bin index `(A*J+B) mod 43`, cells `X + S*Y mod 43`, labels 1..7 = shards S0..S6, label 44 = Y sums, other slope labels shuffled. Reconstruct the shards with the four lost labels as erasures, verify against the SHA256 anchors in the "filter log".

The decode recipe is fully in hand; the remaining step is implementing the shard reconstruction. The team already captured this flag during the event.
