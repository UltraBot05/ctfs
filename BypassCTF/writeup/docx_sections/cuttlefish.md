# Cuttlefish
category: Pwn
points: 100
author: devjr
file: cuttlefish-handout.tar.gz
flag: BYPASS_CTF{ink_vm_r4w_curs0r_oob_st4ck_r0p_f93cff54}
full: writeup/Cuttlefish.txt

## Description
A small virtual machine runs whatever program you feed it. There is no shell to pop here, read the flag out of /flag.txt on the server.

nc 20.207.193.56 9103

## Solution
The remote service is offline now. The full exploit builder (`cf.py`) is in the team repo; this is the method.

### Overview
The service reads a 4-byte little-endian length, then that many program bytes (max 0x800), and runs them on a small register VM. A seccomp filter kills everything except read, write, open, openat, close, lseek, the stat calls, mmap, munmap, brk, and the exit calls. The VM has no open or syscall opcode, so the flag has to be read by hijacking control flow with a ROP chain. The binary is a stripped PIE and ships with its own glibc 2.35.

### The VM
Eight registers sit at `rsp+0`, and 32 memory cells at `rsp+0x40 + i*8`, both on the interpreter's own stack frame. Opcodes cover immediate load, register moves, add, sub, xor, indexed load and store, indirect load and store, and byte-wise in and out.

### 1. The out-of-bounds bug
`LOADm` and `STOREm` mask the cell index to 0 to 31. `LOADind` and `STOREind` use the full 64-bit register as the index, so the address is `rsp + 0x40 + reg*8` with no bound. Because the cells live on the interpreter's frame, this is an arbitrary read and write along the live stack. We can read the saved canary, the PIE and libc return addresses, and overwrite the interpreter's own return address.

### 2. Map the stack
Dumping the cells past the array shows the layout we need: the canary, the program buffer pointer from `malloc(0x800)`, the return into main (`PIE_base + 0x1761`), and main's return into libc. Subtracting the known offset gives `libc_base = saved_libc_ret - 0x29d90`.

### 3. Write the ROP chain
Using indirect stores, we build a chain over the return slot that sits above the canary, so the canary stays intact and the epilogue check passes. The chain is open, read, write, exit with glibc 2.35 gadgets (pop rdi `0x2a3e5`, pop rsi `0x2be51`, pop rdx and rbx `0x90399`, pop rax `0x45e40`, syscall `0x91206`). The string `/flag.txt` goes at offset 0x700 of the program, and the read buffer at 0x500.

### Traps
- The remote wrapper keeps extra inherited file descriptors open, so `open` returns fd 6, not 3. The chain sweeps fds 3 to 6 to be safe.
- There is no clean `pop rdx; ret` in this glibc, so we use `pop rdx; pop rbx; ret` and push a dummy value for rbx.
