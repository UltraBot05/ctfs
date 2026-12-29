# number station
category: Cryptography
points: 200
author: Jack Sparrow
file: beacon.json
flag: BYPASS_CTF{sm00th_ord3rs_sp1ll_th3_wh0le_s3cr3t}
full: writeup/Number_Station_Writeup.txt
solver: chall/Cryptography/number station/number_station_solver.py

## Description
An old transmitter still broadcasts on a dead frequency. Every cycle it repeats the same three numbers and a burst of static: a modulus, a generator, and a public value from a Diffie-Hellman exchange nobody ever finished. Whoever set up that beacon never rotated the modulus. Whoever picked it never checked what it was made of.

Find the private value behind the public one. The static decodes with it.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
`beacon.json` holds a Diffie-Hellman prime `p` (525 bits), `g = 2`, the public value `A = g^x mod p` and a hex `flag_ciphertext`. The modulus `p` is prime, but `p - 1` is smooth: every prime factor is below about 2^34. Pohlig-Hellman turns the discrete log into 17 small ones, and the private `x` keys an AES decryption of the ciphertext.

### 1. Factor p - 1
GNU `factor` splits `p - 1`:

```sh
factor "$(python3 -c 'import json; print(json.load(open("beacon.json"))["p"]-1)')"
```

It gives 17 distinct primes: 2, 904898101, 2455863073, 3786465197, 3914599631, 4609161301, 5689296659, 7174665863, 8354868023, 8579525827, 8712499427, 10288003463, 12819100267, 14484115433, 15109127641, 15815676271, 17070904247. Their product is exactly `p - 1`. Checking `g^((p-1)/r) != 1` for each `r` shows that `g` has full order `p - 1`.

### Pohlig-Hellman
For each prime factor `r`, set `k = (p-1)/r`. Then `(g^k)^x = A^k mod p`, and `g^k` has order `r`.

So baby-step giant-step on that subgroup gives `x mod r` in about `sqrt(r)` steps. The largest factor needs a table of roughly 131 thousand entries.

### 2. Solve and combine
Run BSGS for each of the 17 factors, then combine the residues with the Chinese remainder theorem. All factors are distinct, so plain CRT gives `x mod (p-1)` directly. The solver checks `pow(g, x, p) == A`.

```python
for r in factors:
    k = n // r
    residues.append(bsgs(pow(g, k, p), pow(A, k, p), p, r))
x = sum(a*(n//r)*pow(n//r, -1, r) for r, a in zip(factors, residues)) % n
```

### 3. Decrypt the static
Serialize `x` as minimal big-endian bytes, hash with SHA-256 and take the first 16 bytes as an AES-128 key (`1aa3de70b844f18354efe63720e61d67`). Decrypt with AES-CTR and a 16-byte all-zero initial counter. We found this format by testing plausible key derivations and modes until the full flag came out.

```python
key = hashlib.sha256(x.to_bytes((x.bit_length()+7)//8, "big")).digest()[:16]
dec = Cipher(algorithms.AES(key), modes.CTR(bytes(16))).decryptor()
```

Solver: `number_station_solver.py beacon.json` (in the challenge folder). It embeds the factor list but checks the product and the generator order, so nothing secret is hardcoded.

### Traps
- The description says nobody "checked what it was made of", which points at `p`. But `p` is prime. The weakness is in `p - 1`.
- The key derivation is not given anywhere. It had to be guessed and confirmed by a readable flag.
