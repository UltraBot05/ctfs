# Pocket Lock
category: Reverse Engineering
board: Rev
points:
author:
file: pocket-lock.zip
flag: RAITCTF{1BDE0DFEBF4D}

## Description
We were handed pocket-lock.zip, which unpacks to a bundled ROM and a catalog. The task is to find the matching ROM, read its CHIP-8 verifier, and recover the key sequence that makes the lock display OPEN.

## Solution
### Overview
The handout is a CHIP-8 ROM whose verifier reads one keypad digit at a time and checks it against a hardcoded pair of immediate values. Each correct digit leaves a status register at zero. Recovering the 12-key sequence that keeps that register zero reaches the OPEN path, and the sequence is the flag body.

### 1. Match the ROM
The README serial `e553aceffc` matches a catalog entry at offset 0x205400, a 266-byte ROM. CHIP-8 programs load at address 0x200, which is where the verifier code begins.

![The bundled ROM matched by serial and the verifier structure at the CHIP-8 load address. | Confirms which ROM and which code region hold the keypad check.](../assets/Rev - Pocket Lock/Pocket_Lock_01_rom_match.png)

### 2. Read the verifier
For each position the verifier waits for one keypad digit, XORs it with two immediate values, and ORs the result into register VC. The accepted digit for a position is the XOR of that position's two immediates.

### Key per position
```
5A^5B  25^2E  98^95  DC^D2  EB^EB  9C^91
3A^35  C0^CE  11^1A  FE^F1  A6^A2  F2^FF
```

### 3. Recover the sequence
A correct digit leaves VC at zero. The opcode `3C00` skips the failure jump only while VC stays zero, so entering the full 12-digit sequence falls through into the OPEN display path. The recovered uppercase key sequence is the flag body.

![The recovered key nibbles and the path that reaches the OPEN display. | Shows VC held at zero across all positions, confirming the sequence.](../assets/Rev - Pocket Lock/Pocket_Lock_02_keys_flag.png)
