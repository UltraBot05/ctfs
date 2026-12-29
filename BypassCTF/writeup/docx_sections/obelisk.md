# Obelisk
category: Pwn
points: 100
author: devjr
file: obelisk-handout.tar.gz
flag: BYPASS_CTF{0b3l1sk_c00k13_typ3_c0nfus10n_4bf63c49}
full: writeup/Obelisk.txt

## Description
It executes the program you send it, one instruction at a time. The flag is at /flag.txt on the server.

nc 20.207.193.56 9104

## Solution
The remote service is offline now. The full driver (`obx_run.py`) is in the team repo; this is the method.

### Overview
Obelisk is a second register VM from the same author, reached the same way: a 4-byte length then the program (max 0x4000). It has the same seccomp allowlist as Cuttlefish, Full RELRO with BIND_NOW, and no arithmetic opcodes at all. The cells are objects with a type and a pointer guarded by a secret cookie. The name points at the real bug, a type confusion, not a plain overflow. Because the `IN` and `OUT` opcodes make the VM interactive, Python does every calculation and feeds results back.

### The cell format
Each cell is 96 bytes in `.bss`: type at +0, size at +8, pointer at +0x10, and a guard at +0x18 equal to `ptr XOR secret`. Inline cells store data from +0x20. The secret is read from /dev/urandom at start and lives in a writable `.bss` global.

### 1. Out-of-bounds inline cell
`NEW_INLINE` never clamps the requested size, so a type-1 cell can claim a huge size and read or write far outside its data in `.bss`. The offset is a full register, so negative offsets reach the secret, the registers and nearby GOT entries.

### 2. Collapse the pointer guard
The secret is writable, so we zero it with the out-of-bounds inline write at `0x4100 - 0xA0 = 0x4060`. With the secret zero, the heap guard check `guard == ptr XOR secret` becomes `guard == ptr`. A forged type-2 cell with its pointer and guard set to the same value now passes, giving an arbitrary read and write with no XOR to solve.

### 3. Description of the leak and chain
Reading the GOT entry for read gives `libc_base = GOT[read] - 0x114760`. Reading libc `environ` (`libc_base + 0x222200`) gives a stack address. We scan down from environ for `libc_base + 0x29d90`, which is main's saved return, then poke an open, read, write, exit ROP chain over it with the same glibc 2.35 gadgets as Cuttlefish. The string and buffer go just above the chain, and fd 6 is used on the remote.

### Traps
- "No arithmetic" is a distraction. The interactive `IN` and `OUT` opcodes let Python compute every address, so the missing opcodes do not matter.
- The real key is that the cookie is a writable global. Zero it and the type-2 guard is worthless.
