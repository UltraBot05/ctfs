# Jackson's Lost Patrol
category: OSINT
points: 150
author: jasuskixd
file: Jackson's Lost Patrol.zip
flag: BYPASS_CTF{7h3_5n0w_k3p7_0ur_53cr37}

## Description
A Jackson patrol disappeared while searching the abandoned highway, and the settlement has received no word since. Ellie recovered a folded survey map and a collection of uncertain sightings from their last shelter. The landmarks are familiar, but the observations do not align with the map as expected. Somewhere in those scattered records lies the route they actually followed.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The zip holds `Jacksons_Lost_Patrol.png`, a 186x31 strip that looks like coloured static. A `tEXt` chunk named `Survey` describes a small survey puzzle, and a private `caPT` chunk holds an encrypted second PNG. Solving the survey gives the key for `caPT`. The second PNG is an atlas-and-plates map that yields a `DISPATCH-...` seed, which opens a 17-record puzzle chain stored in `aSTr` chunks. Record 17 is the flag. The full solver is `jackson_solve.py` in `writeup/Jacksons_Lost_Patrol_Solution_Bundle.zip`.

### 1. Locate the 54 sightings
The strip is six 31x31 panels. The `Survey` JSON gives seven terrain colours, five anchor colours with known logical coordinates, and nine noisy 5x5 sightings per panel. Each panel is scrambled by its own affine map mod 31:

```
X = ox + ux*x + vx*y  (mod 31)
Y = oy + uy*x + vy*y  (mod 31)
```

The anchors at logical (0,0), (1,0) and (0,1) fix the map and the other two check it. Undo the map, then slide each sighting over the logical grid in all eight rotations and reflections. The correct centre has exactly two wrong cells, and every one of the 54 sightings has a unique match.

### Archive key
```
token = sha256(json.dumps(centers, separators=(",",":"))).hexdigest()
key   = sha256(token.encode("ascii")).digest()
block_i = HMAC-SHA256(key, nonce || u32be(i))
```

The token is `84c2d823...404380b`. XOR the `caPT` payload with the concatenated blocks and inflate it. The result is a 1910x1280 PNG whose SHA-256 equals the `sha256` value stored in the first image, so this layer verifies itself.

### 2. Read the dispatch from the inner map
The inner PNG has a 96x96 Base32 atlas, six 11x11 numbered plates and a "SURVEY R2, 1 BAD" range table. Colour-matching each plate against the atlas in eight orientations gives three candidate spots per plate. The range table decides: exactly 14 of the 15 squared distances must hold. The bad reading is A-E = 921 (the real value is 784). Read the atlas letter under each numbered cell, plates A to F, and Base32-decode the 92 characters:

```
DISPATCH-BAB24261FF450D5F0081B4FD9ED84EE549AB4F0EDC23AD2F
```

### 3. Run the record chain
Record n is `zlib.decompress(ct XOR SHAKE256(b"BT" || u32be(n) || prev))`. For record 1, `prev` is the dispatch. After that it is the previous record's two answers joined by one `\n`. A wrong answer breaks the next decompression.

| Records | Puzzles | How solved |
|---|---|---|
| 1 to 16, most types | Polyform foundry, signed roads, nonogram, knapsack, stable matching, hidden tree, causal order, grammar, transit routes, star plates, reservoir flow, 3-D scans, ledger, alignment, cargo, shared rig, timetable | General solvers reused from Aster Meridian |
| 12 | Coupled placement | `bb.cpp` branch and bound over the 11 sites, best cost 8273 |
| 4, 7, 14, 15, 16 | Anonymous landmarks, walking survey, clock synchronisation, line of sight, alias notebooks, anisotropic survey | Six new solvers, each checked against the hash stored in the puzzle data |
| 17 | Plain text | The flag |

The walking survey allows seven wrong terrain readings. Trying all 24 mappings of the four direction symbols from every start recovers `15,8` to `12,14`, which matches the stored SHA-256.

### Traps
- Using the first SHA-256 digest directly as the HMAC key gives garbage. The key is the hash of the ASCII hex token.
- Line of sight has 42 rays: 18 meet at the real point (-388,-184,19), 14 meet at a consistent decoy and 10 are noise. Count support, do not take the first intersection.
- Work on the original PNG bytes. A screenshot or WebP copy loses the private chunks.
