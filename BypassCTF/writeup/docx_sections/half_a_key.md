# Half a Key
category: Cryptography
points: 150
author: Jack Sparrow
file: leak.json
flag: BYPASS_CTF{c0ppersm1th_sees_th3_h4lf_y0u_h1d}
full: writeup/Half_a_key_Writeup.txt
solver: chall/Cryptography/Half a key/Half_a_key_Solver.py

## Description
A courier's keybox uses RSA-1024 to wrap a radio key. During a supply raid you recovered the public modulus, the public exponent, the wrapped (encrypted) key material, and a damaged copy of the private prime p -- the top bits survived, the bottom bits did not.

You do not have the whole prime. You do not need the whole prime.

Factor the modulus, recover the key, and read what it protects.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
`leak.json` gives the RSA modulus `N`, `e = 65537`, the high bits of the 512-bit prime `p` (`p_high_bits_known`), `unknown_bits = 200` and a 45-byte `flag_ciphertext`. We know 312 of the 512 bits of `p`, which is enough for Coppersmith's method to recover the rest and factor `N`. The flag itself is AES-encrypted with a key taken from the top of `p`.

### 1. Set up the polynomial
The supplied high bits are already shifted into place: `p0 % 2^200 == 0`. So `p = p0 + x` with `0 <= x < 2^200`. Define `f(x) = p0 + x`. The true suffix `x0` satisfies `f(x0) = 0 mod p`, where `p` is an unknown factor of `N`.

### Coppersmith bound
For a 1024-bit `N` with balanced primes, a root of `f(x) = 0 mod p` is recoverable when `x < N^(1/4)`, about `2^256`.

Our 200-bit unknown is well below that, so a small lattice is enough.

### 2. Build and reduce the lattice
We used SymPy's LLL instead of SageMath. With `m = 4` and `t = 4` the eight polynomials are `N^4`, `N^3 f`, `N^2 f^2`, `N f^3`, `f^4`, `x f^4`, `x^2 f^4`, `x^3 f^4`. Each one is divisible by `p^4` at `x0`. Substitute `x -> X*x` with `X = 2^200`, put the coefficients in an 8x8 matrix and run LLL. A short row gives a polynomial whose value at `x0` is smaller than `p^4` and divisible by it, so it is zero over the integers, and its integer roots include `x0`.

```python
polys = [N**(m-i) * f**i for i in range(m)] + [x**j * f**m for j in range(t)]
basis = Matrix([[int(Poly(g, x).nth(j)) * X**j for j in range(m+t)] for g in polys])
reduced = basis.lll(delta=Rational(99, 100))
```

Each candidate root is checked with `N % (p0 + x) == 0`. The recovered suffix is `614536646317710055448007604011020257642502632855452107806323`. Then `q = N // p` and `d = pow(e, -1, (p-1)*(q-1))`.

### 3. Decrypt the flag
The ciphertext is 45 bytes, not the 128 bytes of an RSA-1024 block, and raw RSA decryption gives garbage. There is no separate wrapped-key field. After testing key derivations from the primes, the one that worked is AES-128-CTR, key = first 16 bytes of `p` (big-endian, 64-byte encoding), initial counter = 16 zero bytes. The key is `89b6cd5edabddfc89a675210862ad7dd`. Re-encrypting the plaintext reproduces the given ciphertext.

```python
key = p.to_bytes(64, "big")[:16]
dec = Cipher(algorithms.AES(key), modes.CTR(bytes(16))).decryptor()
flag = dec.update(ct) + dec.finalize()
```

Solver: `Half_a_key_Solver.py leak.json` (in the challenge folder and in `writeup/Half_a_key_Writeup.txt`). LLL takes a few tens of seconds. SymPy's LLL needed an exact-rounding patch (`mfloor` replaced by integer division) to stay correct with large integers.

### Traps
- The AES key only uses the top 128 bits of `p`, and all of those are in the leaked 312 bits. `--fast` decrypts straight from `p0` without any lattice work. We still factored `N` because the challenge asks for it.
- The leaked value is already shifted. Shifting it left by 200 again gives a wrong `p0`.
