# Overlook Milepost
category: OSINT
points: 100
author: jasuskixd
file: Overlook Milepost.zip
flag: BYPASS_CTF{7h3_r04d_83nd5_70w4rd_h0m3}
full: writeup/Overlook_Milepost_Writeup.txt
solver: chall/OSINT/Overlook Milepost/Overlook_Milepost_Solver.py

## Description
A Jackson scout found a marked trail map inside a lookout station beyond the highway. The patrol report contains measurements made from several landmarks, but some readings conflict with one another. The map may still reveal where the missing scouts stopped and what they recovered at those locations.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The zip holds a 148x37 PNG and the description. The PNG has a large text chunk named `Survey` with JSON describing four 37x37 charts, six landmarks per chart, seven range observations per chart and an encrypted 20-page notebook. Locating the 28 observation points gives a token that opens page 1. Each page is a puzzle whose answer opens the next. Page 20 is the flag. The solver is `Overlook_Milepost_Solver.py` (in the challenge folder and in full in `writeup/Overlook_Milepost_Writeup.txt`).

### 1. Read the survey
Pillow exposes the chunk directly as `Image.open(path).info["Survey"]`. Each chart is scrambled by an unknown affine map mod 37. Find the six landmark pixels by their exact RGB colours, then fit each physical coordinate separately: enumerate the two coefficients (0 to 36), let the first landmark fix the offset, and keep the pair that maps every landmark correctly.

### 2. Locate the observations
For each observation, try every logical cell that is not a landmark and keep the unique one that matches exactly five of the six squared distances. That is the "conflicting readings" in the description: one distance per observation is wrong. Map the cell back through the affine map and record its terrain index.

```
cand = [(x,y) for x in range(N) for y in range(N) if [x,y] not in L
        and sum((x-u)**2+(y-v)**2 == r for (u,v),r in zip(L,obs)) == 5]
```

The 28 rows `[chart, x, y, terrain]` are serialised as compact JSON and hashed with SHA-256. The token is `011ad8c3...1cb25850`.

### Notebook key schedule
```
key      = sha256(prev.encode() + salt)
stream_c = HMAC-SHA256(key, u16be(page) || u32be(c))
plain    = zlib.decompress(body XOR stream)
```

Each page also stores the SHA-256 of its plaintext, so every page checks the answer that opened it.

### 3. Solve the notebook

| Page | Puzzle | Method |
|---|---|---|
| 1 | 49-tile mural | Rotated edge matching with border constraints, propagation and backtracking |
| 2 | Constant-acceleration track | Solve velocity and acceleration from two ticks, verify all detections |
| 3, 4 | 3-D scans, landmark plate | Signed axis permutations (and scales), count matching translations |
| 5 | Clock calibration | Majority fit of affine clocks mod 10007, invert and order events |
| 6, 7 | Routes, gate schedules | Path search with voucher and pruning; infer gate period, phase and span first |
| 8 | Registry matching | Signed axes and offsets from repeated differences, match four of five channels |
| 9 to 15 | Placement, cargo, graph cut, triangulation, alignment, knapsack, polyform cover | Backtracking and dynamic programming |
| 16, 17 | Affine survey beacon, ray intersection | Fit affine frames from triples; keep the point supported by 24 ranges or 18 rays |
| 18, 19 | Walking map, alias matching | Brute force with exact error counts, check the stored answer hash |
| 20 | Flag | Decrypt and verify SHA-256 |

### Traps
- Each observation has exactly one false range, so requiring all six distances finds nothing.
- The notebook HMAC counter packs the page as a 16-bit value and the block index as 32-bit.
