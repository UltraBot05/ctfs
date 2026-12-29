# When the Network Went Dark
category: Cryptography
points: 200
author: jasuskixd
file: when_the_network_went_dark.zip
flag: BYPASS{the_infection_outlived_the_network_bb44fd920c4bb893a5893dbd70065310}
full: writeup/When_the_Network_Went_Dark_Writeup.txt
solver: chall/Cryptography/When the Network Went Dark/When_the_Network_Went_Dark_Solver.py

## Description
Decades after the outbreak, an abandoned FEDRA relay network continues to transmit fragmented recordings. The operators are long gone, but something within the corrupted signals has survived.

Flag format: BYPASS{...}

## Solution
### Overview
The zip contains the generator `cordyceps.py` and `recovered_signal.json`, which holds 12 captures and an encrypted transmission (nonce, ciphertext, tag). The key is SHA-256 of the 12 secret S matrices and six small "strain" vectors. Every capture hides the same 144 x 13 matrix H, whose entries are tiny. Combining the captures as a lattice exposes H, and that gives the strains and the S matrices.

### 1. Read the generator
Each capture row is `[t, g, a, b]` with

`b = a*S + g*H[t]*E (mod q)`

Here q is a different prime near 8192 for each capture, S is a 38 x 6 secret, E is a 13 x 6 secret, and H is shared. Each row of H is six integers z in [-2, 2], the six neighbour products `z[i]*z[i+1]` and one triple product `z[0]*z[2]*z[4]`. Each capture contains 132 of the 144 timestamps.

```python
packed = json.dumps([matrices, sorted(strains)], separators=(",", ":")).encode()
key = hashlib.sha256(b"CORDYCEPS/2\x00" + packed).digest()
```

### 2. One set of constraints per capture
We divided each row by g mod q and stacked `W = [A/g | B/g]` (132 x 44, rank 44). Columns of H*E lie in the column space of W, so every vector Z with `W^T Z = 0 mod q` gives a constraint. That is 88 constraints per capture. We padded Z with zero rows at the 12 missing timestamps to get 144 coordinates.

### 3. Intersect the captures with LLL
We started from the identity basis of Z^144. For each capture, we restricted the basis to vectors satisfying its constraints mod q, then ran LLL before adding the next capture. Hidden-subspace vectors face fewer effective constraints per dimension (roughly q^(7/13) against q^(88/144) for a generic vector), so they become relatively short as captures are added. After 11 captures there was a clear gap: the 13 shortest vectors had log2 lengths of about 81.6 to 82.0, and the next one was 93.3.

### 4. Saturate and read off the strains
The 13 short vectors span the right rational subspace but carry extra integer scaling. We removed it with the column Hermite normal form and ran LLL again:

```python
U = hermite_normal_form(V).inv() * V
L = U.lll(delta=Rational(99, 100))
```

Exactly six vectors had all entries in [-2, 2]. These are the strains. We normalised each so its first nonzero entry is positive and sorted them, as the generator does.

### 5. Recover S and decrypt
Any basis H' of the same subspace works. For each capture we solved `B = [A | diag(g) H'] * [S; E'] mod q` (51 unknowns per column) and kept the top 38 rows as S. We then rebuilt the key, checked `hmac(key, b"verify\0" + nonce + ct) == tag`, and XORed the ciphertext with `shake_256(b"radio\0" + key + nonce)`.

Solver: `chall/Cryptography/When the Network Went Dark/When_the_Network_Went_Dark_Solver.py`. It uses NumPy, SymPy and a small C++/GMP LLL helper that it compiles itself. It was tested on x86-64 Linux and takes a few minutes.

### Traps
- One capture alone leaks too little. The hidden structure only stands out once many captures share the same H.
- The flag format is `BYPASS{...}`, not `BYPASS_CTF{...}`.
