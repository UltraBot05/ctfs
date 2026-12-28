# Vantage

**Category:** Cryptography · **Points:** 200 · **Author:** devjr
**Files:** `cipher.py` (the spec), `output.txt` (12-byte nonce + ciphertext)
**Flag:** `BYPASS_CTF{4ff1n3_c1ph3r_f4k3_sb0x_l1n34r_br34k_129_qu3r13s}`

## Intro

Vantage is a custom 128-bit block cipher: an 8-bit S-box, a GF(2^8) MDS diffusion layer, and a 10-round key schedule, run in counter mode. We get `cipher.py` with the full spec, `output.txt` with the nonce and ciphertext, and one freebie, the message starts with the 16 ASCII bytes `vantage-markets:`. We never recover the key, and we never need to.

## The S-box is the hole

The cipher reads like AES, so we looked at the one part that is supposed to be nonlinear, the S-box:

> `SBOX = [_rotl8(gmul(x, 0x03), 1) for x in range(256)]`

It multiplies the byte by 3 in GF(2^8) and rotates the result left by one bit. Both operations are linear over XOR, so `SBOX(a ^ b) == SBOX(a) ^ SBOX(b)`. The S-box is the component that normally stops a cipher from being written as a linear function, and here it does nothing of the sort.

Nothing else restores nonlinearity. The MDS layer is linear over GF(2^8), and adding a round key is an affine shift, a XOR with a constant. Stacking linear and affine steps ten times is still affine. So for any fixed key, the whole block cipher is:

> `E_key(x) = L(x) ^ B_key`

`L` is a public linear map, and `B_key` is an unknown constant that depends on the key.

## Cancelling the key

Take any two 16-byte counter blocks x and y:

> `E_key(x) ^ E_key(y) = L(x) ^ L(y)`

`B_key` cancels, so the difference does not depend on the key at all. That means we can compute it with the provided `cipher.py` using an all-zero key:

> `E_key(x) ^ E_key(y) = E_0(x) ^ E_0(y)`

## Recovering the keystream

In CTR mode, `C_i = P_i ^ KS_i`, where `KS_i = E_key(nonce || i)`. The known header gives us the first keystream block directly:

> `KS_0 = C_0 ^ "vantage-markets:"`

For every later block we use the zero-key difference to step from `KS_0`:

> `KS_i = KS_0 ^ E_0(nonce || 0) ^ E_0(nonce || i)`

Then `P_i = C_i ^ KS_i` for each block, and the plaintext with the flag falls out. The secret key never enters the math.

## Traps

- The scary numbers (128-bit key, 10 rounds, an MDS layer) do not matter once the S-box is linear. Check the confusion step first.
- You do not need to build `L` by hand. The zero-key encryption from the supplied `cipher.py` gives you the differences for free.
- One known plaintext block is enough to anchor the whole CTR keystream.

## TL;DR

Vantage's S-box is a GF(2^8) multiply plus a bit rotate, both linear, so the entire cipher is affine: `E_key(x) = L(x) ^ B_key`. XORing two encryptions cancels `B_key`, and the difference is key-independent, so a zero key reproduces it. Recover `KS_0` from the known 16-byte header, step to every other keystream block with zero-key differences, and XOR to decrypt.

## Reproduce

1. Put the solver in the same folder as the original `cipher.py` and `output.txt`.
2. No dependencies beyond Python 3 and the provided `cipher.py`.
3. Run `python vantage_solve.py` (`py vantage_solve.py` on Windows). It loads `cipher.py`, reconstructs the keystream, asserts the plaintext starts with `vantage-markets:`, and prints the flag.

## Full solver

```python
#!/usr/bin/env python3
"""VANTAGE CTF solver: known 16-byte header, no key recovery needed.

Place this file next to cipher.py and output.txt, then run:
    python3 vantage_solve.py
"""

from pathlib import Path
import importlib.util
import re

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("vantage_cipher", ROOT / "cipher.py")
vantage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vantage)

capture = (ROOT / "output.txt").read_text()
nonce = bytes.fromhex(re.search(r"nonce\s*=\s*([a-fA-F0-9]+)", capture).group(1))
ciphertext = bytes.fromhex(re.search(r"cipher\s*=\s*([a-fA-F0-9]+)", capture).group(1))
known_header = b"vantage-markets:"
assert len(known_header) == 16

# C0 XOR P0 reveals the first 16 keystream bytes.
known_keystream = bytes(c ^ p for c, p in zip(ciphertext[:16], known_header))

# Because all layers are affine, E_K(X) XOR E_K(Y)
# equals E_0(X) XOR E_0(Y) for *any* secret key K.
zero_key = bytes(16)
baseline_first = vantage.keystream_block(zero_key, nonce, 0)
plaintext = bytearray()

for counter, offset in enumerate(range(0, len(ciphertext), 16)):
    baseline_current = vantage.keystream_block(zero_key, nonce, counter)
    keystream = bytes(a ^ b ^ c for a, b, c in zip(
        known_keystream, baseline_first, baseline_current
    ))
    plaintext.extend(
        c ^ k for c, k in zip(ciphertext[offset:offset + 16], keystream)
    )

assert plaintext.startswith(known_header)
print(plaintext.decode("ascii"))
flag = re.search(rb"BYPASS_CTF\{[^}]+\}", plaintext)
assert flag, "No flag found"
print("Flag:", flag.group().decode("ascii"))
```
