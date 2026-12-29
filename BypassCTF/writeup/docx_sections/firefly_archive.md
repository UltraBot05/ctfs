# Firefly Archive
category: Cryptography
points: 200
author: jasuskixd
file: firefly-archive.zip
flag: BYPASS_CTF{second_order_descent_7497eb5d25611640406119fd7a02f154}
full: writeup/teammate/Firefly_Archive.txt

## Description
Deep inside an abandoned FEDRA research facility, the Fireflies discovered two encrypted archives documenting the same Cordyceps mutation. Something changed between the recordings. Hidden within their disagreement lies the last surviving secret.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The zip holds the generator `challenge.py`, the public arithmetic `jet_spec.py` and `instance.json`. The generator takes the 15 intersection points of 7 lines over `F_p[i]` (p = 2^31-1, i^2 = -1) and gives each point a second-order jet: position, slope and curvature. Two versions of the jets are encoded as weighted moment tables of degree 25. In `vellum` the jets sit on the original lines. In `glass` the curvature is different and the whole set is pushed through a quadratic (Cremona) change of chart, so lines become conics. The key is SHA-256 of the 15 records `(x, y, curvature difference)` in sorted order, and the seal carries an HMAC that confirms the key.

### 1. Recover the jets from the moments
Each table entry is a binomial-scaled weighted sum of `x^a * y^b` expanded to second order around every jet. After dividing out `comb(25,a)*comb(25-a,b)` we have moments. A Hankel matrix of these moments has rank 3 x 15 = 45, because each jet adds three terms (value, first and second derivative). From the rank-45 basis we built the multiplication-by-x and multiplication-by-y operators, wrote y as a polynomial in x using a cyclic vector, and factored the characteristic polynomial of the x operator. Each factor appears with multiplicity 3, and its roots are the 15 x-coordinates. Evaluating the y polynomial and its first two derivatives at each root gives y, slope and curvature.

```python
h = hankel(small, small); reduced, rank = h.rref()   # rank == 3*POINTS
tx = inv * hankel(basis, basis, dx=1)
ty = inv * hankel(basis, basis, dy=1)
```

### 2. Match the two point sets
In `vellum`, the 15 points lie six at a time on 7 lines. In `glass`, they lie six at a time on 7 conics. We found the lines from point pairs and the conics by fitting through random 5-point subsets. To match points, we compared cross-ratios: a line is parametrised by x, and a conic is parametrised by the pencil of lines through one of its points. Each line matched exactly one conic and one ordering, which gives the full point correspondence.

### 3. Solve the chart map and compare curvature
The inverse chart sends each glass point to its vellum point by `x = N1(q)/D(q)` and `y = N2(q)/D(q)`, where N1, N2 and D are quadratics in the glass coordinates. Every matched pair gives two linear equations in the 18 coefficients, and the kernel is one-dimensional. Pushing each glass jet through this map gives the same position and slope as the vellum jet but a different curvature. Each record is `(x, y, curvature_glass - curvature_vellum)`.

### 4. Derive the key and open the seal

```python
key = key_for(records)   # sha256(b'jet-switch/v1/key/' + sorted packed values)
assert hmac.digest(key, b'jet-switch/v1/mac/' + ct, 'sha256').hex() == seal['mac']
pad = hashlib.shake_256(b'jet-switch/v1/pad/' + key).digest(len(ct))
```

XOR with the pad gives the flag. The full solver is `writeup/teammate/Firefly_Archive.txt` (Python 3.11+, needs `python-flint` for the matrix work over `F_p`).

### Traps
- Every characteristic-polynomial factor repeats three times. Expecting simple roots hides the jet structure.
- Positions and slopes agree after the chart change, and only the curvature differs. The key still hashes x and y too, in vellum coordinates and sorted order.
