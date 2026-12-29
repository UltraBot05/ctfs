# Aster Meridian
category: OSINT
points: 250
author: jasuskixd
file: Aster Meridian.zip
flag: BYPASS_CTF{aster_meridian_4736c9080580fed527069271c3a36b3f}
full: writeup/Aster_Meridian_Writeup.md
solver: writeup/Aster_Meridian_Solution_Bundle.zip

## Description
A Firefly surveyor vanished outside the quarantine zone. A weathered map is the only surviving record of her final journey.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The zip holds one PNG, `Aster_Meridian.png`. It shows a 96x96 letter atlas, six small numbered plates and a table of squared distances between the plates. Placing the plates on the atlas and reading the letters under their numbered cells gives a Base32 string that decodes to a `DISPATCH-...` value. That value is a decryption seed, not the flag. The PNG also carries 61 encrypted `aSTr` chunks. Records 1 to 60 are HTML bulletins with two puzzles each, and the answers to one record are the key for the next. Record 61 is the flag.

### 1. Place the plates on the atlas
The atlas characters are the 32 symbols of the Base32 alphabet (`A-Z`, `2-7`), each on a coloured terrain cell. Each plate matches a colour patch of the atlas in some rotation or reflection, and the distance table confirms the positions. One reading is deliberately wrong: `CD = 1901`, where the real squared distance is `1764`. Choose the placement that satisfies every other distance.

### 2. Read the dispatch seed
Read the atlas character under each numbered waypoint, in number order, plates A through F. Concatenate, add Base32 padding and decode:

```
DISPATCH-01629CC0CE001A579D554B8DF018F5B5DD0F5FD99705ACAD
```

### 3. Extract the records
Walk the PNG chunk list and keep every `aSTr` chunk. Each payload is a big-endian u32 sequence number followed by ciphertext. `Aster_Meridian_extract_records.py` (in the challenge folder) dumps them to `aster_record_chunks.zip` without touching the image. Do not resave the PNG in an image editor, because that drops the private chunks.

### Record key schedule
```
ks   = SHAKE256(b"AM" || u32be(i) || prev.encode()).digest(len(ct))
html = zlib.decompress(ct XOR ks)
```

For record 1, `prev` is the full `DISPATCH-...` string. For record i+1, `prev` is the two answers of record i joined by a single `\n`. A wrong or badly formatted answer makes the next record fail zlib decompression, so each successful decryption confirms the previous answers.

### 4. Solve the chain
Each bulletin has two `<article>` blocks with a title, a text brief and a JSON data block. Many puzzle types repeat, so we wrote one solver per type and dispatched on the article title. The full solver is `solve.py` plus helpers in `writeup/Aster_Meridian_Solution_Bundle.zip`. It needs `numpy`, `scipy`, `sympy` and `g++`, and prints `rec 1` to `rec 60` and then the flag.

| Stage | What it is | How we solved it |
|---|---|---|
| Map | Atlas, six plates, distance table with one bad reading | Colour-match plates in 8 orientations, keep the placement that fits all distances but CD, read Base32 |
| Chunks | 61 `aSTr` records | Extract raw chunk payloads, decrypt with the schedule above |
| Records 1 to 60, codes | Affine and permutation encodings, base32 with a permuted alphabet, column and carry ciphers | Recover the mapping from calibration pairs, check against the SHA-256 or CRC32 given in the data |
| Records 1 to 60, damaged data | Broken archives, logbooks, split codewords, erased stripes | Use the CRCs, parity and chain links provided, ignore valid-looking fragments that fail them |
| Records 1 to 60, geometry | Star plates, 3-D scans, perspective surveys, ray and range beacons | Match point sets under signed axis permutations, reject the false measurements by counting support |
| Records 1 to 60, optimisation | Job shop, routes with checkpoints and vouchers, cargo, coupled placement | Branch and bound, min-cost flow, stateful shortest path; a small C++ branch and bound (`bb.cpp`) for the 11-site placement |
| Records 1 to 60, CSPs | Nonograms, Latin cages, polyomino covers | Encode constraints and search |
| Record 61 | Plain UTF-8 text | The flag |

### Traps
- The `DISPATCH-...` string looks like a final answer. It only opens record 1.
- The coupled-sensor puzzle contains a consistent wrong model with more supporting rows than the real one, so a plain majority vote picks the wrong coefficients.
- Transit puzzles need checkpoints in order, a one-time voucher, gate times and every line colour. The plain cheapest path is wrong.
- The answer join is exactly one `\n` with no trailing newline.
