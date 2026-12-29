# The Reservoir Crossing
category: Miscellaneous
points: 100
author: jasuskixd
file: The_Reservoir_Crossing.txt
flag: BYPASS_CTF{c4rry_7h3_w319h7_70937h3r}
full: writeup/The_Reservoir_Crossing_Writeup.txt
solver: chall/Miscellaneous/The Reservoir Crossing/The_Reservoir_Crossing_Solver.py

## Description
A small group of survivors attempted to cross a flooded reservoir with a limited supply of food and fuel. Their route register contains several plans, measurements and conflicting schedules. Determine which plans could actually have worked, and the register may reveal why the group never reached its destination.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The `.txt` handout is JSON with three fields: `register` (three plaintext optimisation problems), `token` (how to combine their results) and `notebook` (a salt, the decryption rule and 21 encrypted pages). The three results hash into a token that opens page 1. Each page is a puzzle whose exact answer string opens the next, and page 21 is the flag. Every page has a SHA256 check, so a wrong answer shows up at once. Our solver is `The_Reservoir_Crossing_Solver.py`, kept next to the handout in the challenge folder (NumPy, SciPy, NetworkX): `python The_Reservoir_Crossing_Solver.py The_Reservoir_Crossing.txt`.

### 1. Solve the register
- Fuel route: node 0 to node 13 under a fuel budget, with an optional portal trip that costs 4 time units. Dijkstra over `(node, portal used, fuel)`, ordered by time, then fuel, then portal use. The direct edge is already best: `[17,5,0]`.
- Dispatch jobs: 12 jobs, one worker, any subset. Check each subset by earliest-deadline-first and rank by highest profit, then lowest finish time, then smallest bitmask: `[250,30,3821]`.
- Relief assignment: 8x8 assignment where exactly two group-0 missions get group-0 couriers. Enumerate all 8! assignments and compare `(cost, vector)`: `[72,[3,0,4,6,7,2,5,1]]`.

### 2. Make the token
Put the three results in one array, serialise with compact separators, and hash.

```
[[17,5,0],[250,30,3821],[72,[3,0,4,6,7,2,5,1]]]
sha256 -> 118b96c7e5f9b1decd189f4e6955a19baffb89e48e04ab35275c3614cf02c3ab
```

### 3. Decrypt a page
For page n, the HMAC key is SHA256 of the previous answer (UTF-8) followed by the salt bytes. The stream is HMAC-SHA256 blocks over `uint16_be(n) || uint32_be(counter)` with the counter from zero. XOR with the Base64-decoded body, zlib-inflate, check the stored SHA256.

```
key = sha256(prev.encode() + salt).digest()
blk = hmac.digest(key, struct.pack(">HI", n, ctr), "sha256")
```

Page 1 uses the token. Later pages use the previous page's exact answer string, with no spaces and no trailing newline.

### 4. The 20 pages
| Page | Puzzle | Method and checkpoint |
|---|---|---|
| 1 | Time-window route with voucher | DAG DP with non-dominated labels; cost 184, arrival 42, voucher `E188` |
| 2 | Fixed-point instrument, 6 false readings | Simulate candidates; false ticks `24,36,72,76,104,116` |
| 3 | 24x24 nonogram with erased runs | Line patterns, propagation, quadrant and diagonal totals |
| 4 | Seven crews, two jobs each, shared rig | Exact cover over feasible pairs; cost 10572 |
| 5 | 8x8 Latin square with cages | Row permutations and cage pruning |
| 6 | Hierarchy from noisy distances | Five-of-seven vote, merge by height |
| 7 | Min-cost flow | Integral min-cost flow; cost 164427914 |
| 8 | Objects with two totals and class counts | Enumerate class-constrained combinations |
| 9 | Two registries, signed axis permutation | Transform from calibration, match on 4 of 5 channels |
| 10 | Quadratic assignment | Branch and bound with a Hungarian lower bound; cost 8021 |
| 11 | Bin packing with conflicts | Bitmask DP |
| 12 | Balanced cut with quotas | Enumerate left sets; cost 1797 |
| 13 | 56-gon triangulation | Interval DP; cost 45051 |
| 14 | Weighted binary grammar | CYK; cost 111 |
| 15 | 3D knapsack | Meet in the middle, 12 plus 12 items; benefit 1500 |
| 16 | Permuted mixed-radix digits | Infer permutation from probes; value 3131670507290 |
| 17 | Byte-register VM | Try all 7! opcode maps, invert the program |
| 18 | Nine-tap causal filter | RANSAC drops 9 bad readings; rotation 83, CRC32 check |
| 19 | Constant-acceleration track | Enumerate bounded parameters, exact hit every frame |
| 20 | Job shop, 5 jobs, 3 machines | Memoised DFS with bounds; makespan 32 |

Page 20's answer opens page 21, which is the flag in plain text.

### Traps
- The page 2 clock shift comes out as -1. That is correct, because simulated positions start at index zero.
- Tie-break rules are part of each answer. Read the stated order (cost, then vector, then mask) literally, or the hash fails.
