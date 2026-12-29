# Quarantine Ward Six
category: Forensics
points: 100
author: jasuskixd
file: Quarantine_Ward_Six.sqlite
flag: BYPASS_CTF{7h3_d00r5_cl053d_47_d4wn}
full: writeup/teammate/Quarantine Ward Six.txt

## Description
FEDRA personnel abandoned a records terminal when Ward Six was sealed. Some versions of the medical register contradict each other, and a few entries appear to have been rewritten during the evacuation. The last committed record may explain what happened to the patients before the doors were permanently closed.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The SQLite database holds a versioned patient register (`patient`), a table of committed heads (`commits`), a `note` table with the rules, and an encrypted notebook (`sealed_notes`). Replaying only the committed, CRC-valid revisions of every patient gives a register token. That token opens page 1 of the notebook, and each page's puzzle answer opens the next. There are 21 puzzle pages, and page 22 is the flag. Our solver is the teammate script `writeup/teammate/Quarantine Ward Six.txt` (a Python file). It uses only the standard library and opens the database read-only.

### 1. Filter the revisions by CRC
Each `patient` row has `id`, `before`, `after`, `patch` and `crc`. The note says to check CRC32 on the stored patch text, whitespace included, before parsing JSON. 403 of the 589 revisions pass. Some of the valid ones still belong to unused branches.

```python
if zlib.crc32(patch.encode("utf-8")) == crc:
    records[pid, after] = (before, json.loads(patch))
```

### 2. Replay the committed chain
For each of the 31 patients we started at `commits.terminal` and followed `after` to `before` until the all-zero hash, then replayed that chain oldest first. A patch is either `["base", cells]` or `["add", index, delta]`. After each step, the SHA-256 of the compact JSON of the cells (`separators=(",", ":")`) must equal that revision's `after` hash. 217 patches are used in total.

### 3. Build the register token
The token is the SHA-256 of the compact JSON of the sorted list of `[patient_id, final_cells]` pairs. It starts with `7e4d6f02` and ends with `91d1fbf`.

### 4. Decrypt the notebook pages
`sealed_notes` holds a salt and a list of pages. Page n is decrypted with the previous answer (the token for page 1):

```python
key = sha256(answer.encode() + bytes.fromhex(salt)).digest()
pad = hmac.digest(key, struct.pack(">HI", n, block_index), "sha256")
plain = zlib.decompress(body XOR pads)   # then check page sha256
```

Each 32-byte block of the base64-decoded body uses its own pad. Every page carries a SHA-256, so a wrong answer is caught at once.

### 5. Solve the 21 pages
Each page is JSON with the rules and evidence. The answer to page n opens page n+1.

| Page | Puzzle | How we solved it |
|---|---|---|
| 1 | Payments ledger | Vote terminal clock offsets, match payments to credits, apply refunds, report mismatched balances |
| 2 | Journal | Calibrate two media clocks, rebuild the SHA-256 hash chain back to genesis |
| 3 | Weaves | Undo move-to-front, invert BWT, chain chunks by parent CRC |
| 4 | Inscription | Intersect possible splits of glossed examples to get each symbol's code |
| 5 | Chronology | Groups fix consecutive slots, weighted sums pick orders, CRC32 picks the answer |
| 6 | Damaged copies | Undo one indel and one substitution, check CRC32 |
| 7 | Job shop schedule | Depth-first search with bounds for minimum makespan |
| 8 | Seating | Constraint backtracking |
| 9 | Range press | Exact integer arithmetic decoding, CRC32 |
| 10 | Perspective survey | Homography from 4 control points with exact fractions, 5 outliers allowed |
| 11 | Quadratic clocks | Vote on quadratic fits from point triples, solve for target ticks |
| 12 | Stations | Place stations from offset constraints, keep the layout with 6 bad edges |
| 13 | Fragments | Undo rotations and merge overlaps mod 101 |
| 14 | Stripes | Rebuild the lost lane by XOR parity |
| 15 | Directory | Replay checkpoint, rollback, rename and XOR journal |
| 16 | Serial lanes | Lane order and XOR mask from calibration pairs |
| 17 | Blocks | Undo running XOR, chain blocks by parent CRC |
| 18 | Feedback | Find affine map mod 256 from calibration, undo feedback |
| 19 | Scan | Find framed records by marker `9d5352`, follow digest links |
| 20 | Coefficients | Solve degree-5 polynomial per stripe mod p |
| 21 | Replicas | Pick the byte per column that satisfies each frame CRC |

Pages 14, 16, 17 and 18 rebuild an archive whose SHA-256 is given, and the answer is bytes 256 to 304 of it. Page 21's answer opens page 22, which holds the flag in plain text.

### Traps
- The CRC is over the stored patch bytes, whitespace included. Re-serialising the JSON first breaks it.
- Many valid revisions sit on unused branches. Only the chain reachable from `commits.terminal` counts.
