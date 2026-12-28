# The Last Ration
category: Cryptography
points: 200
author: jasuskixd
file: the_last_ration.zip
flag: BYPASS{the_last_ration_off_western_avenue_8d168f7023313690cb5ae2066e48d87c}

## Description
Salt Lake's quarantine zone has fallen silent. Three dispatchers left behind conflicting ration records, and the final shipment never arrived. Hidden among their discrepancies lies the last surviving transmission.

Flag format: BYPASS{...}

## Solution
### Overview
The zip holds the generator `salt_lake.py` and the data `quarantine_receipts.json`. There are 88 secret 2-byte words: 64 are shared by all three dispatchers, and each dispatcher has 8 of its own. The key is SHA-256 of the 64 shared words in a fixed order. Each dispatcher publishes 26 receipts, which are linear sums of its words modulo a 61-bit prime with the low 16 to 20 bits cut off. One dispatcher leaks too few bits, but the shared words tie all three together, and lattice reduction recovers every byte.

### 1. Read the generator
Each dispatcher renames its 72 words with a random fractional-linear map `x -> (a*x+b)/(c*x+d) mod 2147483647` and shuffles them. Each receipt is `[cut, salt, coefficients, reading >> cut]` with

`reading = salt + sum(coef_j * balance_j) mod q`

where q is one of `2^61-1`, `2305843009213693921` and `2305843009213693907`. The key and seal are:

```python
key    = sha256(b"SALT-LAKE/QUARANTINE\x00" + b"".join(shared_words)).digest()
stream = shake_256(b"dispatch\x00" + key + nonce).digest(len(flag))
tag    = hmac(key, b"receipt\x00" + encrypted + nonce, sha256)
```

The shared words are ordered by their alias in dispatcher A's list.

### 2. Match tickets across dispatchers
A fractional-linear map is fixed by three points. For dispatchers A and B, we guessed three ticket pairs, built the map between their alias lists, and counted how many other A tickets landed in B's list. A correct guess gives 64 hits, which identifies the shared words and lines them up across all three dispatchers.

### 3. Reduce to bytes
A word is two bytes (p, r), and each dispatcher reads it differently:

- A: `p + 256*r` (little endian)
- B: `256*p + r` (big endian)
- C: `p + 256*(255 - r)`

All three readings are linear in the bytes, so the unknowns are 176 bytes in total (64 shared words plus 3 x 8 local words, two bytes each). Each receipt is a modular linear equation in those bytes. The hidden low `cut` bits act as a small error term.

### 4. Lattice
We wanted small values (bytes in 0..255 and errors below 2^cut) that satisfy many modular equations, which is a short-vector problem that LLL solves. The solver adds equations one at a time to keep the reduction fast. In our run the correct bytes appeared after 63 of the 78 equations.

### 5. Decrypt
We rebuilt the key from the 64 shared words in A's alias order, checked the HMAC seal, and XORed the dispatch with the SHAKE-256 stream.

Solver: our teammate's `solve.py`, described in `writeup/teammate/the_last_ration.txt`. The script itself is not in our repo copy. It needs `fpylll` and `cysignals` on Linux or WSL, runs for 5 to 15 minutes, and resumes from `state.pkl` if stopped.

### Traps
- Working on one dispatcher at a time fails, because its receipts leak fewer bits than it has unknowns.
- The flag format is `BYPASS{...}`, not `BYPASS_CTF{...}`.
