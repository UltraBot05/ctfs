# Reliquary
category: Pwn
points: 150
author: devjr
file: reliquary.tar.gz
flag: BYPASS_CTF{sl4b_uaf_d3r1v3d_l34ks_orw_345b817a}
full: writeup/Reliquary-writeup.txt

## Description
An old reliquary service still runs, cataloguing its relics long after the keepers abandoned it. One relic was never meant to leave the vault, retrieve it.

nc 20.207.193.56 9101

## Solution
The remote service is offline now. The full exploit (`exploit.py`) is in the team repo; this is the method.

### Overview
Reliquary is a heap note-taker with five menu options: forge, inspect, reforge, discard, leave. It is a stripped PIE with Full RELRO, NX and a stack canary, and it ships the exact glibc 2.35 and loader the server used. The imports include `seccomp_init` and `seccomp_rule_add`, and the filter blocks execve, so this is an open, read, write challenge. The bug is a use-after-free in a custom slab allocator that leads to arbitrary read and write, then a ROP chain.

### The menu and the allocator
Forge allocates a 48-byte relic struct (fd, size, data pointer) plus a data buffer and reads into it. Inspect writes the buffer back, our read primitive. Reforge reads into the buffer, our write primitive. The program uses its own allocator in `.bss`, not malloc: fixed 48-byte chunks carved from an array at `base + 0x40e0`, with a LIFO free list at `0x40c8`. Each relic uses two chunks.

### 1. The use-after-free
Discard pushes the struct and its data buffer onto the free list but never clears the table slot, so `table[i]` still points at the freed struct. Inspect and reforge keep working on it.

### 2. Leak PIE
Forge relic 0, discard it, then inspect it. Freeing wrote a `.bss` chunk pointer into the freed data buffer, which inspect prints. Subtracting the pool offset gives `binary_base = leaked - 0x40e0`.

### 3. Overlap for arbitrary read and write
The next forge pops two chunks, and the new data buffer lands on top of the old struct that `table[0]` still references. Whatever we type becomes that relic's size and data pointer. Setting size and pointer, then inspecting or reforging, reads or writes any address.

### 4. Leak libc and the stack, then ROP
Read the GOT entry for puts (`binary_base + 0x3f88`) to get `libc_base = leaked - 0x80d70`. Read libc `environ` (`libc_base + 0x222200`) for a stack address, then dump near it and search for `libc_base + 0x29d90`, which is main's saved return. Overwrite it with an open, read, write, exit chain, then choose leave to return into it.

### Traps
- On the remote, open returns fd 6, not fd 3, because the socket wrapper holds the low descriptors. The chain uses `mov [rdx], rax` to copy the real fd from open straight into read's fd slot, so it works whatever the fd is.
- The program does one read per input, so a large chain can arrive fragmented. Writing the chain 8 bytes at a time makes it reliable over the network.
