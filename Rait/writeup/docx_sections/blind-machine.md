# Blind Machine
category: Reverse Engineering
board: Rev
points: 500
author:
file: blind-machine.zip
flag: RAITCTF{N0r1h_5tar}

## Description
We were handed blind-machine.zip with no remote service. It unpacks to a stripped 64-bit ELF (blind-machine), a 59-byte WebAssembly module (renderer.wasm), and a plates folder with four rendered glyph images. Everything needed to recover the flag is offline.

## Solution
### Overview
The ELF renders glyph plates by feeding per-cell numbers through a tiny WASM transform. A table of 40 small values sits in .rodata, and each value drives one glyph. The flag is not drawn in the plates; it comes from two parity bits extracted per glyph, 40 glyphs giving 80 bits, which decode to the 10-character flag body.

### 1. Read the WASM transform
Dumping renderer.wasm with wasm2wat shows one exported function f(x) that mixes XOR, a multiply, a left rotation, an add, and a 16-bit mask.

### The renderer function
```
f(x) = (rotl32((x ^ 0x5a17) * 0x45d9f3b, 11) + 0x9e37) & 0xffff
```

This is the only nonlinear step, so reproducing it exactly is what lets us run the whole pipeline offline.

### 2. Find the 40-word table
Running strings on blind-machine shows it loads renderer.wasm and supports --render and --render-all. An objdump of .rodata has a table of 40 uint16 values at offset 0x31c0. Every value is between 0 and 14, with many zeros and ones, which looks like a brute-force counter that stopped on a 2-bit condition rather than random data.

![The .rodata dump with the table of 40 uint16 values at offset 0x31c0. | These 40 small values are the per-glyph inputs the flag is built from.](../assets/Rev - Blind Machine/pdf_03.png)

### 3. Reverse the glyph logic
Disassembling around 0x1a3b shows how each cell `i` (0..39, with `plate = i // 10`) is processed. It builds an input, runs f on it, then XORs in a second per-cell constant. The low 6 bits of that result pick the glyph shape, rotation, flip, and center mark.

### Per-cell computation
```
x  = ((plate + 1) * 33 + i * 23 + 0x45) ^ words[i]
r9 = (i * 0x53 + plate * 11) ^ f(x)
lo6 = r9 & 0x3f
```

![Disassembly around 0x1a3b showing the input calculation and the WASM call loop. | Confirms the exact constants and the second XOR that the solver reproduces.](../assets/Rev - Blind Machine/pdf_04.png)

### 4. Extract the flag bits
Because `words[i]` is always small, the generator could not have matched all 6 glyph bits. The property that never collides is the pair of parity bits over alternating positions of `lo6`. For each glyph we take `p2` (parity of bits 5,3,1) then `p1` (parity of bits 4,2,0). Forty glyphs give 80 bits, which group into 10 ASCII characters.

```python
p2 = bin(lo6 & 0b101010).count("1") & 1
p1 = bin(lo6 & 0b010101).count("1") & 1
bits += f"{p2}{p1}"
```

![The solver reproduces f, reads the 40 words, and decodes the parity bits. | Running it prints the flag, closing the offline recovery.](../assets/Rev - Blind Machine/pdf_05.png)
