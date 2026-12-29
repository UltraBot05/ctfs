# Doomsday
category: Reverse Engineering
board: Rev
points:
author:
file: doomsday.zip
flag: RAITCTF{t1ck_t0ck_b00m_d3fus3d}

## Description
We were handed doomsday.zip, which unpacks to a single x86-64 ELF binary. The flag is stored encrypted inside the binary and recovered by static analysis, with no need to run it.

## Solution
### Overview
The binary keeps an encrypted flag block in .rodata and a routine that XORs each byte with a position-dependent key. Reading the disassembly gives both the ciphertext and the key schedule, so the flag comes out without executing anything.

### 1. Locate the encrypted block
The encrypted flag sits in .rodata at VA 0x60c0 and is 31 bytes long.

```
6f0502061a342115014de0e1ceecafc5c6ebd9f2f9bd88bad68a8689326c72
```

![The encrypted .rodata block and the per-byte XOR decode routine in the ELF. | Static reading only, so the flag is recovered without running the binary.](../assets/Rev - Doomsday/Doomsday_01_ciphertext.png)

### 2. Read the decode routine
The disassembly at 0x29c0 to 0x29e7 applies a simple per-index XOR with a key that steps by 7 each byte.

### Decode
```
plain[i] = encrypted[i] XOR ((7*i + 0x3d) & 0xff)
```

### 3. Recover the flag
Applying that transform to the 31 ciphertext bytes yields the printable flag, which matches the RAITCTF format.

![Applying the XOR transform to the block and checking the decoded flag. | Confirms the key schedule is correct and produces a valid flag.](../assets/Rev - Doomsday/Doomsday_02_decode_flag.png)
