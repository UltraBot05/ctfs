# Hollow Automaton
category: Reverse Engineering
points: 200
author: jasuskixd
file: Hollow_Automaton.cvm
flag: BYPASS_CTF{hollow_automaton_02be89f94ee7acaa85671ca7c3b50e9f}
full: writeup/teammate/Hollow_Automaton.txt

## Description
An abandoned FEDRA controller still holds the remnants of its final operation. Its operator disappeared before the system could be shut down.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The file is a `CVM3` container: a small byte VM with packed instructions, scrambled exports and unnamed opcodes, plus a 6,500-instruction program and its final memory. Running the program backwards gives a `DISPATCH-...` string. The dispatch opens an archive of 55 records. Records 1 to 54 hold two puzzles each (108 puzzles, 94 different kinds), each record's answers open the next one, and record 55 is the flag in plain text.

Our write-up file `Hollow_Automaton.txt` is also the solver. It needs numpy and scipy, recomputes everything from the `.cvm` in about 20 seconds, and has one function per puzzle kind. `--answers` prints every answer.

### 1. Split the chunks
After the `CVM3` magic, the file is a list of `<4-byte name><u32 BE length><data>` chunks.

| Chunk | Content |
|---|---|
| HEAD | Notes on the VM (80 byte cells) |
| ASMB | 48 instructions as 3 logical and 3 physical bytes |
| TRCE | 100 short runs: cells before, instructions, exported cells after |
| PROG | The real program, 6,500 physical instructions |
| TERM | The 80 exported cells after the program |
| ARCI, ARCV | Archive description (JSON) and the 55 encrypted records |

### 2. Undo the instruction packing
Physical bytes are the logical (opcode, a, b) bytes in a different order, each XORed with a constant. For each pair of positions, the most common XOR value wins, with 46, 46 and 47 votes out of 48. The few rows that disagree are damaged on purpose.

### 3. Undo the export wiring
Exported cells are shuffled and each is XORed with its own constant. A run has only 2 to 5 instructions, so almost every cell is untouched, and the same majority vote over the 100 runs gives the shuffle and the constants.

### 4. Name the opcodes
There are 7 opcodes and 7 operations (XOR, ADD, ROL, SWAP, MIX, MUL, XORMIX). Of the 5,040 assignments, exactly one reproduces all 100 runs. The next best reproduces 44.

### 5. Run PROG backwards
Every operation has an inverse. XOR, SWAP and XORMIX undo themselves, ADD and MIX become subtraction, ROL becomes a right rotation, and MUL by `2b+1` is undone by its inverse mod 256, which exists because `2b+1` is odd. The recovered start memory is `"CV" | length | text | CRC32 | padding`. The CRC32 checks out and the text is the dispatch.

### Record key
```
keystream = SHAKE256("HA" || u32be(record) || previous)
record    = zlib_inflate(block XOR keystream)
```

For record 1, `previous` is the dispatch. After that it is the previous record's answers, in printed order, joined by a newline. A wrong answer makes the next record fail to inflate.

### 6. Solve the 108 puzzles
Each record is a `CVM4` container of `SPEC` text and JSON observations. The same few methods solve most kinds:

| Method | Used for |
|---|---|
| Majority vote | Bit and byte permutations with XOR masks, affine maps (Serial Operators) |
| Running code backwards | The smaller VMs inside records |
| RANSAC | Linear models with false rows over Z, GF(p) and GF(2) (Interaction Ghost) |
| Berlekamp-Welch | Polynomials and rational functions with false points (Rational Refraction, Numbered Shares, Field of Mirrors) |
| L1 linear programming | Sparse false readings |
| Meet in the middle | Subset sums |
| Dynamic programming | Alignment, parsing, Viterbi, routes, triangulation |
| Dijkstra and search | Labyrinth, timetable, scheduling, nonogram, tilings (Polyform Foundry, Cipher Cages, Mosaic of Salt) |
| FFT and tone correlation | Audio puzzles |
| CRC32 or SHA-256 check | Picking the right candidate where a hash is supplied (Broken Telegraph, Column Cipher) |

Record 55 does not start with `CVM4` and decodes directly to the flag.

### Traps
- The damaged `ASMB` rows mean a strict match fails. Use majority votes.
- MIX and XORMIX with the same source and destination register cannot be undone. The solver asserts that the program never does this.
