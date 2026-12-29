# Forbidden Signal
category: Cryptography
points: 150
author: Jack Sparrow
file: transmissions.json
flag: BYPASS_CTF{053407e2800721e405e47803e978b8a6}
full: writeup/Forbidden_Signal_Writeup.txt
solver: writeup/Forbidden Signal

## Description
The checkpoint's radio authenticator signs every patrol log with AES-GCM so nobody can fake an "all clear". Whoever built it was in a hurry: every transmission from this post uses the exact same nonce.

You intercepted two signed patrol logs sent under that nonce. You do not have the key, and you are not going to get it. You do not need it.

Forge a valid authentication tag for the transmission in target_aad / target_ct (given in the handout), the one the checkpoint has not seen yet but will accept the moment a correct tag arrives.

Flag format: BYPASS_CTF{<the forged tag, lowercase hex, no spaces>}

## Solution
### Overview
`transmissions.json` holds one nonce, two AES-GCM messages (`ct1`, `ct2`, one 16-byte block each, empty AAD) with their tags, and a target message (`target_aad` = "checkpoint-clear-signal", 23 bytes, and a 48-byte `target_ct`). Nonce reuse lets us recover the GHASH key `H` and the tag mask `S` from the two tags. With those two values we can tag any message under that nonce, without the AES key.

### GCM tag
`tag = GHASH(H, aad, ct) XOR S`, with `H = AES(key, 0)` and `S = AES(key, nonce || 00000001)`.

`S` depends only on the key and nonce, so both logs share the same `S`.

### 1. Write out the two tags
All arithmetic is in GF(2^128), where addition is XOR. With one ciphertext block and no AAD, GHASH has two terms, the block `C` and the length block `L`:

```text
T1 = C1*H^2 + L*H + S
T2 = C2*H^2 + L*H + S
```

Both messages have the same length, so `L*H` is the same in both.

### Recovering H
`T1 + T2 = (C1 + C2) * H^2`, so `H = sqrt((T1 + T2) / (C1 + C2))`.

Every element of GF(2^128) has exactly one square root, `x^(2^127)`, and the inverse is `x^(2^128 - 2)`, so there is a single candidate for `H`.

### 2. Solve for H and S
This gives `H = e2032769e3f7a4366054554d6d02e010`. Then `S = T1 + GHASH(H, "", C1) = 16c50c5ddd77686e7710f2d7c3f07bf1`. The solver also checks that `T2 + GHASH(H, "", C2)` gives the same `S`.

```python
inverse = power(num(c1) ^ num(c2), 2**128 - 2)
h = power(mul(num(t1) ^ num(t2), inverse), 2**127)   # square root
s = num(t1) ^ ghash(h, b'', c1)
```

### 3. Forge the target tag
`tag = GHASH(H, target_aad, target_ct) XOR S`, written as lowercase hex inside the flag wrapper.

Solver: `writeup/Forbidden Signal/forge.py`, standard library only, run from the `writeup` folder:

```text
python -I "Forbidden Signal/forge.py" "../chall/Cryptography/Forbidden Signal/transmissions.json"
```

The handout gives nothing to check the target tag against, so we tested the code instead. The GHASH function passes a known test vector, and with random keys the same code forged 20 of 20 tags that matched real AES-GCM output from the `cryptography` package.

### Traps
- Bit order. GCM puts the lowest power of x in the leftmost bit. The element 1 is `0x80...0` and the reduction constant is `0xE1` in the top byte. Normal integer bit order gives wrong products.
- Padding. The AAD and the ciphertext are each padded to 16 bytes separately, and the length block holds the real lengths in bits.
