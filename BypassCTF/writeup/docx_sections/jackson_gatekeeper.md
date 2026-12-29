# Jackson Gatekeeper
category: Reverse Engineering
points: 100
author: jasuskixd
file: Jackson_Gatekeeper.bin
flag: BYPASS_CTF{7h3_l47ch_k3p7_175_pr0m153}
full: writeup/Jackson_Gatekeeper_Writeup.txt

## Description
The control unit from Jackson's old gate has stopped responding to its operators. Its surviving diagnostics include examples of the controller interpreting unfamiliar instructions. Tommy believes the device stored more than the usual entry and exit records; restoring its intended program behavior may reveal what it remembered.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The binary is a custom stack VM container (`JGATE4`) with a JSON header and 7,200 bytes of packed code. Five modules each use their own random opcode numbering, and the header gives 80 calibration examples per module. We recovered the opcode maps, ran the 20 programs, and hashed the final states into a token. The token opens a sealed 21-page notebook. Pages 1 to 20 are puzzles whose answers key the next page, and page 21 is the flag.

### 1. Parse the file
| Offset | Contents |
|---|---|
| 0-6 | `JGATE4\0` |
| 7-10 | JSON header length, little-endian |
| 11 on | JSON header, then the packed programs |

Each instruction is 3 bytes: a physical opcode and a 16-bit LE argument. The VM has a stack, eight registers and a PC counted in instruction words. All values are 16-bit and wrap mod 65536.

### 2. Recover the opcode maps
A calibration example gives an instruction plus the stack before and after. For example, opcode 129 with stack `[..., 46164, 54921]` leaves `37888`, and `46164 & 54921 = 37888`, so 129 is a candidate for AND. We implemented all 16 operations and kept, for each opcode, only those that reproduce stack, registers and PC in every example. The intersection leaves exactly one operation per opcode in each module. In module 0, for instance, 221 is PUSH, 191 is JNZ and 122 is ADD. The other modules use different numbers.

### 3. Run the programs and build the token
The instruction at word `pc` sits at byte `program["offset"] + 3 * pc` after the header. Start each program from the stack and registers in the JSON, and run until PC equals the word count. JNZ pops a condition and jumps if it is nonzero.

```
packed = json.dumps(terminals, separators=(",", ":"), ensure_ascii=True)
token  = hashlib.sha256(packed.encode("ascii")).hexdigest()
```

`terminals` is the list of `[stack, registers, pc]` in module and program order. The token is `36a03859...49616e21`.

### Notebook page key
```
key   = SHA256(previous_answer_utf8 || salt)
block = HMAC-SHA256(key, u16be(page) || u32be(counter)), counter from 0
page  = zlib_decompress(base64_body XOR stream)
```

For page 1, the previous answer is the token. After that it is the exact canonical answer to the previous page. Each page carries the SHA-256 of its plaintext, which confirms the answer.

### 4. Solve the notebook
Several puzzle types also appear in Feral Circuit, so we adapted those solvers.

| Page | Puzzle | Approach |
|---|---|---|
| 1, 3, 20 | Reversible byte VMs | Recover packing, export order and opcode map, then run backwards |
| 2 | Finite-state encoder | Infer output and next-state tables from compound traces |
| 4 | Detector grid | Linear equations with outlier rejection and trusted row and column sums |
| 5 | Unknown network | Bus permutation, then adjacency equations |
| 6 | Nonlinear parity | Fit Boolean functions over GF(2), invert the byte permutation |
| 7 | Postfix calculator | Test the operator mappings against calibration |
| 8 | Interference spectrum | Branch-and-bound weighted graph colouring |
| 9 | State bus | Invert the state-dependent output map |
| 10 | Modular state update | Solve two linear equations, reverse the recurrence |
| 11 | Integer lifts | Undo `cells[i] += c * cells[j]**2` in reverse order |
| 12 | Rotated bit bus | Bit permutation and XOR mask by consensus |
| 13 | Affine operations | Each letter's affine map, then reverse the program |
| 14, 15 | Halfword and predicate machines | Opcode fit, invert the operations |
| 16 | Black pendulum | Search initial states for `v += impulse - x // divisor; x += v`, then fit gain, bias and clock shift |
| 17 | Ghost instrument | Affine fit that rejects rows from the decoy model |
| 18 | Reversible loom | Search rule byte and rotation, run backwards |
| 19 | Weighted syntax | Dynamic programming over binary parse trees |

The loom update is `(A, B) -> (B, A XOR F(B))`. It is invertible as `(newB XOR F(newA), newA)` even when `F` is not. We tried all 256 rule bytes on the calibration traces, recovered the export rotation and reversed the 3,612 steps.

### 5. Reproduce
`solve_jackson.py Jackson_Gatekeeper.bin` recovers the opcode maps and token from scratch, then decrypts every page using our checkpoint of the 20 answers and checks each SHA-256. `--dump notes` writes the decrypted puzzles to disk.

### Traps
- We first expected the VM token to be the flag. It is only the key to the first notebook page.
- In the loom, an array-index shift of 45 corresponds to a two-bit left rotation of the 47-bit integer. The wrong rotation convention stops page 19 from decrypting.
