# Clockwork Requiem
category: Reverse Engineering
points:
author:
file: Clockwork_Requiem.cvm
flag: BYPASS_CTF{clockwork_requiem_f38c7f1ac5e4b2e2c79f95b27d2120c6}

## Description
The handout was a single CVM3 virtual machine container, `Clockwork_Requiem.cvm` (SHA-256 `a48dbf71...dcd0923ff`).

## Solution
### Overview
This is the largest member of the CVM3 family (see Hollow Automaton and Pittsburgh Checkpoint). The container holds a small byte VM with packed instructions and scrambled exports, a program and its final memory. Running the program backwards gives a dispatch string, which opens a chain of 61 encrypted records. Records 1 to 60 hold two puzzles each, 120 in total, and record 61 is the flag. Neither the `.cvm` nor our solver bundle `Clockwork_Requiem_Solver.zip` was kept in the repo, so this section follows our recovery notes.

### 1. Decode the instruction packing
Parse the CVM3 chunks (`ASMB`, `TRCE`, `PROG`, `TERM`, `ARCI`, `ARCV`). Each physical instruction is a triple, and the XOR masks are 117 for the first operand, 158 for the opcode and 3 for the second operand.

### 2. Recover the export map
The 100 `TRCE` examples give the export permutation and the per-cell XOR masks. The recovered map reproduces every exported byte in every trace.

### 3. Run the program backwards
Undo the export map on `TERM`, then apply the inverse of each `PROG` instruction from last to first. The resulting `CV` frame has a matching CRC32 and contains `DISPATCH-9927B37413FDF6BD03939E75862524944384AA9E80D74667`.

### Record key
```
stream = SHAKE256("CR" || u32be(sequence) || previous_utf8)
record = zlib_inflate(ciphertext XOR stream)
```

For record 1, `previous` is the dispatch. A `CVM4` record can hold several SPEC and DATA pairs. Solve each pair in printed order and join the answers with LF, with no trailing LF, to form the next `previous`. Because each record must inflate, it also confirms the batch of answers before it.

### 4. Solve the 120 puzzles
Most puzzle kinds also appear in Hollow Automaton, Pittsburgh Checkpoint or Saint Mary's Circuit, for example Interaction Ghost, Rotated Bit Bus, Numbered Shares, Rational Refraction, Resonance Kernel, Packed Oracle, Sheared Codebook, Clockwork Labyrinth, Textile Codec, Broken Telegraph, Nonlinear Parity, Polyform Foundry, Integer Lifts, Weighted Syntax and Blackout Timetable. The approaches described in those sections carry over. Our write-up lists all 120 answers in archive order, so any single puzzle can be checked on its own.

### 5. Reproduce
Extract `Clockwork_Requiem_Solver.zip` next to the `.cvm`, install the dependencies (`numpy scipy networkx pillow sympy z3-solver`), and run `python clockwork_recover.py Clockwork_Requiem.cvm`. The script caches answers in `.clockwork_work`. Run it in a fresh directory for a clean solve. Some puzzles take a while.
