# tweaked
category: Reverse Engineering
points: 200
author: devjr
file: tweaked
flag: BYPASS_CTF{tw34k3d_sb0x_n0t_4es_tr4c3_m3_1f_u_c4n}
full: writeup/tweaked_writeup.txt
solver: chall/Reverse Engineering/tweaked/solve.py

## Description
A cracked licensing server left one binary behind. It validates keys with what the vendor swears is industry-standard crypto — symbols and all. One binary, one flag: recover the key it actually accepts. Don't trust everything you see.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
`tweaked` is a 64-bit Linux ELF that is not stripped. It has a tidy `verify_license` function that yields a flag-shaped string, but `main` can never reach it. The real check is a 50-byte per-character transform built around the AES S-box, with its tables decoded at startup by a constructor that changes the decoding under a debugger. Every byte is checked independently, so the transform inverts directly.

### 1. Read the symbols
`readelf -sW tweaked` gives `main` (0x1240), `verify_license` (0x14e0), `boot` (0x1140) and the encoded tables `eTGT` (0x20e0), `eR` (0x2120), `eK2` (0x2160), `eK1` (0x21a0) and `eSBOX` (0x21e0). We disassembled each function with `objdump -d -M intel --disassemble=<name>`.

### 2. Rule out the decoy
`verify_license` wants 44 bytes with `input[i] ^ DKEY[i] == DCT[i]`, which reverses to `BYPASS_CTF{d3c0y_v3r1f13r_n0t_th3_r34l_fl4g}`. The call in `main` is guarded like this:

```
x = (unsigned int)(length - 0x61c88647);
if (((x * x - x) & 1) != 0)
    if (verify_license(input, length)) puts("Access granted.");
```

`x*x - x = x*(x - 1)` is a product of two consecutive integers, so it is always even and the branch never runs. The binary prints `Incorrect.` for the decoy.

### 3. Read the real check
The reachable path in `main` requires 50 characters and checks each one:

```
v = (SBOX[input[i]] + K1[i]) & 0xff
v = rol8(v, R[i])
assert v ^ K2[i] == TGT[i]
```

The S-box is the standard AES one, but nothing else here is AES.

### 4. Decode the tables like boot does
`boot` runs from `.init_array` before `main`. It calls `ptrace(PTRACE_TRACEME)`. When that succeeds (no debugger), the tables are XOR-decoded with 0x3c. Under a debugger it uses 0xc3 and builds wrong tables. One more detail: the first byte of each decoded array comes from a value already in a register, and the loop reads the encoded array only from index 1.

| Array | First register byte |
|---|---|
| SBOX | 0x5f |
| K1 | 0xb8 |
| K2 | 0xf0 |
| R | 0x38 |
| TGT | 0xfb |

`.rodata` has the same file offset and virtual address (0x2000), so the symbol addresses can be sliced straight from the file.

### Inversion
```
rotated   = TGT[i] ^ K2[i]
sbox_byte = (ror8(rotated, R[i]) - K1[i]) & 0xff
char      = inverse_SBOX[sbox_byte]
```

The AES S-box is a permutation, so the inverse table exists. The solver `solve.py` (in the challenge folder) does this for all 50 positions, re-checks each byte with the forward formula, and also prints the decoy for comparison. The original binary answers `Correct! The flag is ...` for the recovered key.

### Traps
- The decoy flag looks valid and the function name invites it, but the guard is always false.
- XOR-ing every stored byte with 0x3c gives a wrong first byte in each table. Use the register value for index 0.
- Stepping through in a debugger makes `ptrace` fail and switches the mask to 0xc3.
