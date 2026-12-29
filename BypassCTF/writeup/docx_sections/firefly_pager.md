# firefly pager
category: Hardware
points: 150
author: Jack Sparrow
file: handout.zip
flag: BYPASS_CTF{F0LLOW_THE_C4LL_GR4PH}
full: writeup/Firefly_Pager.txt

## Description
A courier's pager was pulled off a body at a checkpoint. Its firmware still boots, still "transmits", and the Fireflies clearly trusted it with something. One routine inside produces the device's one-time code. Another routine, sitting right next to it and just as polished, produces nothing that is ever sent anywhere -- but it looks exactly like the real thing if you stop reading too early.

Find the code that is actually reached from reset, not the code that merely compiles.

Target: handout/firefly_pager.bin -- a raw ARM Cortex-M0 (Thumb) firmware image, no OS, no symbols. Load address 0x0. There is no real hardware for this: reverse it statically, or emulate it (Ghidra + emulator of your choice, or Unicorn). If you emulate: the device "sends" its output by writing one byte at a time to address 0x40000000.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The handout is a 417-byte raw Cortex-M0 image. It contains two similar routines, and only one is reached from reset. Instead of judging which routine looks right, we emulated the firmware from the reset vector and recorded the bytes it writes to the output register at 0x40000000.

### 1. Read the vector table
The first two little-endian words are the initial stack pointer, 0x20004000, and the reset vector, 0x00000009. The low bit marks Thumb mode, so execution starts at 0x8. That code branches to the startup routine at 0xf8.

### 2. Follow the real call graph
From 0xf8 the firmware prepares some state, generates a byte stream, XORs it with embedded data and writes each result byte to 0x40000000. The decoy routine sits beside it but is never called on this path.

### 3. Emulate and capture the output
We used Unicorn in Thumb plus M-class mode. Map flash at 0, RAM at 0x20000000 and the output page at 0x40000000, set SP and the Thumb bit in xPSR, then start at the reset vector. A write hook collects every byte stored to 0x40000000, and a code hook stops at the `WFI` instruction (bytes `30 bf`).

```
cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
cpu.reg_write(UC_ARM_REG_SP, sp)
cpu.reg_write(UC_ARM_REG_XPSR, 0x01000000)
cpu.hook_add(UC_HOOK_MEM_WRITE, capture)   # addr == 0x40000000
cpu.hook_add(UC_HOOK_CODE, halt)           # stop at WFI
cpu.emu_start(reset, 0x1000, count=1_000_000)
```

The captured bytes are the flag in ASCII. The solver is `solve_firefly_pager.py`, which reads `handout.zip` directly and needs the `unicorn` package.

### Traps
- The unused routine produces a plausible code too. Reading the routines statically without following calls from reset can give the wrong answer. Capturing the actual writes avoids that.
