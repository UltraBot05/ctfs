# Pittsburgh Checkpoint
category: Reverse Engineering
points: 150
author: jasuskixd
file: Pittsburgh_Checkpoint.cvm
flag: BYPASS_CTF{7h3_8r0k3n_9473_r3m3m83r5}
full: writeup/Pittsburgh_Checkpoint_Writeup_Full.txt
solver: writeup/Pittsburgh Checkpoint

## Description
Inside a deserted Pittsburgh checkpoint, an old FEDRA controller survived long after its operators disappeared. Its memory contains unfamiliar instructions, diagnostic traces and several recorded program states. The controller seems to have been used for something beyond ordinary checkpoint operations. Its final output may still be recoverable if the behavior of the machine can be reconstructed from the surviving records.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The file is a custom VM container (`CVM9`). We rebuilt its opcode table from recorded snapshots, ran all 27 programs and hashed the final states to decrypt an inner archive. The archive holds a second VM (`CVM3`) with a program and its final memory. Running that program backwards gives a `DISPATCH-...` string, which opens a 17-stage chain. Stages 1 to 16 hold two puzzles each, and stage 17 is the flag.

The solvers are in `writeup/Pittsburgh Checkpoint/`. `run_all.py` runs everything in about 10 seconds (Python 3.10+ and numpy).

### 1. Parse the CVM9 file
The layout is `"CVM9"`, a u32 LE JSON length (205,630), the JSON, 15,552 bytes of bytecode (9 modules x 3 programs x 96 words) and a 300,938-byte encrypted archive. Each word is 6 bytes: opcode, a, b, c and a 16-bit LE immediate. The machine has 8 registers and 16 memory cells, all 16-bit. The JSON describes the 16 operations but not their opcode numbers, and each module numbers them differently.

### 2. Recover registers and opcodes (s0.py)
The register map comes from joining `physical_probe` with `logical_register_fingerprints`. Each module has 64 before/after snapshots of single instructions. For each opcode, keep only the operations that turn every "before" into its "after". One operation is left for each of the 16 opcodes in all 9 modules.

### Archive key
```
token  = SHA256(compact JSON of the 27 final [registers, memory, pc])
key    = SHA256(token as ASCII)
stream = HMAC-SHA256(key, nonce || u32be(counter)), counter from 0
plain  = zlib_inflate(archive XOR stream)
```

Run each program until PC reaches 96, in module then program order. The token is `2b8810c4...282f1de2`, and the 304,122-byte output matches the SHA-256 given in the JSON.

### 3. Run the CVM3 program backwards (chain.py)
The inner file is a list of chunks: `HEAD` (80 byte cells, 7 operations), `ASMB` (48 logical to physical instruction samples), `TRCE` (100 traces), `PROG` (6,500 instructions), `TERM` (exported final memory), `ARCI` and `ARCV` (stage chain metadata and 17 ciphertexts).

- Encoding: `physical = (a ^ 0x84, b ^ 0xF8, opcode ^ 0xCA)`. Only these pairings give a constant XOR across `ASMB`. A few samples are damaged, so take the most common value.
- Export map: `export[i] = cell[perm[i]] ^ mask[i]`, found by majority vote over the traces.
- Opcode numbers: `0 ROL, 1 XOR, 2 XORMIX, 3 MUL, 4 MIX, 5 SWAP, 6 ADD`. Of all 5,040 orders, only this one gives 0 wrong cells on the 100 traces. The next best gives 82 (`fit_opcodes.py`).

Undo the export map on `TERM`, then apply each inverse from last to first. XOR, XORMIX and SWAP undo themselves, ADD and MIX subtract, ROL rotates right, and MUL multiplies by the inverse of `2b+1` mod 256, which always exists because it is odd. The start memory is `CV | length | data | CRC32 | padding` with a valid CRC32, and the data is `DISPATCH-83A816B536DFDD9B5F1E01B16335DFB5E8C015769C961B9D`.

### Stage key
```
stream   = SHAKE256("SE" || u32be(stage) || previous)
plain    = zlib_inflate(ciphertext XOR stream)
previous = dispatch (stage 1), else the stage's answers joined by LF
```

A wrong answer does not inflate, so each stage checks the previous one.

### 4. Solve the 16 puzzle stages (s1.py to s16.py)
Each record prints its exact answer format. Two methods came up often: RANSAC (solve from a random subset, keep the model with the stated number of bad samples) and opcode fitting (try every opcode mapping on the traces, keep the one with zero mismatches, run the program backwards).

| Stage | Puzzles | Method |
|---|---|---|
| 1 | Weighted Syntax, Ghost Instrument | CYK parse with lowest (cost, tree); RANSAC on sensor A checked against sensor B |
| 2 | Postfix Scriptorium, Nonlinear Parity | All 720 operator maps; degree 2 monomials with GF(2) RANSAC |
| 3 | Rational Refraction, Textile Codec | Berlekamp-Welch for a rational function; undo MTF and BWT, follow the CRC chain |
| 4 | Sheared Codebook, Feedback Alphabet | Bit order by fewest errors plus Hamming(7,4); period and multiplier search |
| 5 | Triangular Function, Packed Oracle | Per-bit GF(2) solve; field masks by majority plus opcode fit |
| 6 | Clockwork Oracle, Interaction Ghost | Export map plus opcode fit; RANSAC over 15 feature pairs |
| 7 | Spectrum Card, Frozen Recurrence | Tone pair demodulation with CRC; order-11 recurrence by RANSAC |
| 8 | Physical Instruction Bus, Halfword Machine | Byte order and masks by majority, opcode fit |
| 9 | Integer Lifts, Adjacent Powers | Subtract `c * cell[j]^2` in reverse; read the permutation directly |
| 10 | State Echo, Trellis Echo | Mealy machine by majority votes; Viterbi decode |
| 11 | Noncommuting Operations, Circular Multiplication | Affine ops from probe pairs; 17-tap kernel mod 257 |
| 12 | Projection Calc, Serial Operators | Totals plus 25 random projections; affine map per letter |
| 13 | Two Half-Rounds, Interference Spectrum | Read F and G from probes; branch and bound 4-colouring |
| 14 | Network Projection, Resonance Kernel | RANSAC per channel with symmetric 0/1 matrix; 9 taps by RANSAC plus CRC32 |
| 15 | Latent Channel, State Bus | Cost-to-go table; direct lookup |
| 16 | Clockwork Labyrinth, Predicate Machine | Dijkstra plus latest-time pass; opcode fit over moduli 3, 5, 7, 11 |

For Clockwork Labyrinth the state is (row, col, key and door status, 4 switch bits). Dijkstra gives the shortest time, 94. A backward pass gives the latest time each state can be reached and still finish. Waiting is always allowed, so at each step we take the first of `D L R U W` that keeps the time within that bound, which gives the lexicographically smallest route. Stage 17 has no puzzle and decrypts to the flag.

### Traps
- The CVM3 opcodes are not numbered in `HEAD` order. That order still matches most trace cells, but the program runs back to garbage.
- In Ghost Instrument, the model that fits most of sensor A (25 of 48 rows) is the fake. The real one fits 23 and agrees with sensor B.
- In Textile Codec, a run repeats an MTF index, not a character, so each repeat needs its own move-to-front step.
- In State Echo, the noisy second emissions are needed as votes to find the next states.
