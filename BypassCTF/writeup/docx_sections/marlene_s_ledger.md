# Marlene's Ledger
category: Cryptography
points: 100
author: jasuskixd
file: Marlenes_Ledger.json
flag: BYPASS_CTF{m3rcy_w45_n3v3r_4_num83r}
full: writeup/marlene's ledger.txt
solver: chall/Cryptography/Marlene's Ledger/solve_ledger.py

## Description
A Firefly researcher left Marlene a notebook filled with field measurements and partially damaged mathematical records. Some observations are consistent while others seem to have been deliberately obscured. The last note was protected by the results of the earlier experiments, leaving its contents hidden after the laboratory was abandoned.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The JSON holds four calibration problems, a token rule and a notebook of 24 encrypted pages. The calibration answers hash to a "native token" that opens page 1. Each page holds a puzzle whose canonical answer string opens the next page, and page 24 is the flag. Every page stores the SHA-256 of its own plaintext, so each answer can be checked before moving on.

### 1. The notebook rule
For page n with the previous answer string:

```python
key = sha256(prev_answer.encode() + salt_bytes).digest()
ks  = b''.join(hmac.new(key, n.to_bytes(2,'big') + ctr.to_bytes(4,'big'), sha256).digest() for ctr in ...)
pt  = zlib.decompress(b64decode(page['body']) XOR ks)
assert sha256(pt).hexdigest() == page['sha256']
```

The salt is stored as a hex string in `notebook.salt`, and `salt_bytes = bytes.fromhex(salt)`. For page 1, `prev_answer` is the native token. For later pages, it is the exact canonical answer of the previous note.

### 2. The native token
The token is the lowercase hex SHA-256 of the compact JSON array of the four calibration answers:

- Linear register over F257: four independent linear systems for a 4x6 matrix, with some outputs erased.
- Damaged polynomial over F65537: 18 points on a degree-6 polynomial, 5 of them wrong. The answer is `[[7 coefficients, constant first], [sorted bad indices]]`.
- Residue seal: CRT over moduli 101, 103, 107, 109, 113, giving `12888184656`.
- Subset moments over F257: choose 6 of 12 elements whose power sums for k = 1..6 match. All 924 subsets are tried, giving `[0,1,2,3,10,11]`.

`solve_cal.py` writes these to `answers.json`.

### 3. The 23 notes
Each note gives evidence and the exact format of its canonical answer. Most are "recover a hidden model from noisy samples". When a note states a fault count, we used consensus (RANSAC): solve from a minimal subset and require exactly `total - faults` agreeing rows.

| # | What it is | How we solved it |
|---|---|---|
| 1 | Affine map with bus permutation, chained capture over F31 | Vote the permutation, fit the map by consensus, invert the chain |
| 2 | Order-11 recurrence over F65537, one bad sample per trace | Fit on equations that use only exact seeds |
| 3 | Invertible GF(2) affine map, 20 bits, sparse faults | Consensus fit of per-bit parity masks, invert |
| 4 | Unknown prime, affine relabel, two degree-8 polys as (sum, product) | Prime by consensus, then `(S +- sqrt(S^2-4Q))/2` |
| 5 | Phase sync on a complete graph over F257, 260 bad edges | Vote each phase over 2-hop paths |
| 6 | Per-channel affine plus CRT, 5 bad channels | Fit channels, CRT with errors, check the hash |
| 7 | Min-cost CYK parse with lexicographic tie-break | Weighted CKY dynamic programming |
| 8 | Triangular quadratic boolean map | Learn each bit's ANF, invert |
| 9 | Pick 15 of 34 bits matching two weighted sums | Meet in the middle |
| 10 | Stream cipher `c = m + k[i%period] + a*c[i-1]` | Brute (period, a), vote the keystream |
| 11 | Nibble Feistel with two unknown S-boxes | Each probe reveals table entries |
| 12 | Congruence tables mod several primes, 3 bad rows each | Consensus 5x5 solves, CRT per unknown |
| 13 | Stateful affine cipher over F257 | Solve 3x3 for (a, b, S0) |
| 14 | Monic degree-9 poly over F257, 5 bad points | Consensus fit, find roots |
| 15 | 7-dim affine map over GF(2^8), 11 bad cells | Consensus GF(2^8) solves, invert |
| 16 | Order-9 recurrence, last 24 of 120 values given | Fit, run backward |
| 17 | Prefix-free 2 to 4 letter code from glosses | Codeword lengths as a CSP, decode |
| 18 | Integer linear model with one interaction term, 14 bad rows | Try all 15 pairs, exact RANSAC |
| 19 | 13x13 bit image, 63 missing cells, parity equations | GF(2) linear solve |
| 20 | Odd exponents mod 65537 | Baby-step giant-step, invert exponents |
| 21 | Quadratic roots chosen by tags, then CRT | Solve `x^2 - Sx + P`, keep the tagged root |
| 22 | Monic degree-9 poly over p near 10^6 | Evaluate all field elements |
| 23 | 32-bit GF(2) affine map, 17 bad probes | Consensus per-bit solve, little-endian ASCII |

### 4. Run the chain
`solve_ledger.py` (in the challenge folder) holds a solver for each note. It only commits an answer when the next page decrypts and its hash matches, and it caches confirmed answers in `chain_answers.json`. Note 23 gives `KRKP5X477YEB2SWGB23BYDUQUNY4TSU5RATZ6J5AZKXCDW4M`, and page 24's plaintext is the flag.

### Traps
- The second calibration answer is nested `[[coeffs],[indices]]`, not flat. The page 1 hash confirmed the nested form.
- When the maths was right but the next page failed, the cause was always the answer string: separators, order, index base, case or zero padding.
