# Vantage
category: Cryptography
points: 200
author: devjr
file: cipher.py, output.txt
flag: BYPASS_CTF{4ff1n3_c1ph3r_f4k3_sb0x_l1n34r_br34k_129_qu3r13s}
full: writeup/vantage_writeup.txt
solver: chall/Cryptography/Vantage/vantage_solve.py

## Description
VANTAGE is our new in-house 128-bit block cipher: an 8-bit S-box for confusion, a GF(2^8) MDS diffusion layer, and a 10-round key schedule. We intercepted a single message; its 16-byte ASCII header ("vantage-markets:") is public. Recover the rest. Files: cipher.py (the spec) and output.txt (nonce + ciphertext).

Flag format: BYPASS_CTF{...}

## Solution
### Overview
`cipher.py` defines a 10-round block cipher used in CTR mode, and `output.txt` gives a 12-byte nonce and the ciphertext. The S-box is linear, so the whole cipher is an affine map for any fixed key. With one known plaintext block, we can compute every other keystream block without recovering the key.

### 1. Read the mode
The keystream block for counter i is the encryption of `nonce || i` (4-byte big-endian counter), XORed with the data:

```python
def keystream_block(master, nonce, ctr):
    blk = bytes(nonce[:12]) + ctr.to_bytes(4, "big")
    return encrypt_block(master, blk)
```

The first ciphertext block XORed with `vantage-markets:` gives the real keystream for counter 0.

### 2. The S-box is linear
```python
SBOX = [_rotl8(gmul(x, 0x03), 1) for x in range(256)]
```

Multiplying by a constant in GF(2^8) and rotating bits are both linear over XOR, so `SBOX(a ^ b) = SBOX(a) ^ SBOX(b)`. The MDS layer is linear and round keys are XORed constants. The full cipher is therefore `E_K(x) = L(x) ^ B_K`, with L public and B_K a key-dependent constant.

### 3. Rule: key-independent differences
`E_K(x) ^ E_K(y) = L(x) ^ L(y) = E_0(x) ^ E_0(y)`

The constant B_K cancels in any XOR of two outputs, so the difference is the same under the all-zero key.

### 4. Rebuild the keystream and decrypt
For each counter i, the real keystream is the known block 0 keystream XOR `E_0(ctr 0)` XOR `E_0(ctr i)`, computed with the provided `keystream_block` and a zero key:

```python
ks0 = bytes(c ^ p for c, p in zip(ct[:16], b"vantage-markets:"))
base0 = vantage.keystream_block(bytes(16), nonce, 0)
ks_i = bytes(a ^ b ^ c for a, b, c in zip(ks0, base0, vantage.keystream_block(bytes(16), nonce, i)))
```

XORing each ciphertext block with its rebuilt keystream gives `vantage-markets:` followed by the flag. Solver: `chall/Cryptography/Vantage/vantage_solve.py` (standard library only, loads the provided `cipher.py`).

### Traps
- The round count, MDS layer and key size do not matter once the S-box is linear. Key recovery is unnecessary.
