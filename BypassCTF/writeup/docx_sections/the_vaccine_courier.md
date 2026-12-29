# The Vaccine Courier
category: Cryptography
points: 100
author: jasuskixd
file: The_Vaccine_Courier.dat
flag: BYPASS_CTF{50m3wh3r3_83y0nd_7h3_w4ll}
full: writeup/The_Vaccine_Courier.txt

## Description
A Firefly courier carried a coded medical dispatch toward the hospital, but the terminal was damaged before it arrived. Redundant observations survived alongside damaged symbols and torn sequences. Recovering the communication requires understanding how the sender protected the information before it was lost.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The `.dat` is a container with five error-correcting-code puzzles and a notebook of 22 sealed notes. Decoding the five records gives a hex "native token". The token opens note 1, the answer to note 1 opens note 2, and so on. Note 22 holds the flag. Every note stores the SHA-256 of its plaintext, so each answer is confirmed when the next note opens.

### 1. Open the container
The file starts with the magic `VAC4`, then a little-endian uint32 length, then that many bytes of JSON with `records`, a `rule` and the `notebook`.

```python
raw = open('The_Vaccine_Courier.dat', 'rb').read()
DOC = json.loads(raw[8:8 + struct.unpack('<I', raw[4:8])[0]])
```

### 2. Decode the five records
For records 0 to 2 the rule says to take the nearest codeword for each received word and write its message bits MSB-first. The codebooks are tiny, so we brute forced them.

| Record | Code | Decoding |
|---|---|---|
| 0 | extended Hamming(8,4) | nearest of 16 codewords |
| 1 | affine Boolean, 6 to 32 bits | nearest of 64 codewords |
| 2 | binary basis, 8 to 24 bits | nearest of 256 codewords |
| 3 | rate-1/2 convolutional | Viterbi with outputs `parity(z&7)`, `parity(z&5)`, end in state 0, drop 2 tail bits |
| 4 | polynomial over F257, degree 9, 22 rows, 4 wrong | Berlekamp-Welch, the 10 coefficients are the bytes |

The bits from records 0 to 2 give 27 bytes, record 3 gives 12 and record 4 gives 10. Concatenated as hex, the token is `d8bfe0cff663d0af055fb88a36b354ba9c312dc13520e652d1a712acb57fe86bd8794e209d0f1d47ea5cb37f4e5263419e`.

### Berlekamp-Welch
Find `Q` and a monic degree-`e` polynomial `E` with `Q(x_i) = y_i * E(x_i)` for every point. Then `P = Q / E`, and the roots of `E` are the bad points.

This is a linear system, so it recovers a polynomial with up to `e` wrong values. Most of the notes reuse it.

### 3. Open the notebook
For note `n`, `key = SHA256(previous_answer || salt)` (note 1 uses the token). The keystream is `HMAC-SHA256(key, uint16be(n) || uint32be(counter))` for counter 0, 1, 2 and so on. XOR it with the base64 body, inflate with zlib, and compare against the page's SHA-256. The previous answer must be the exact canonical string with no trailing newline.

```python
key = hashlib.sha256(ANS[n - 1].encode() + SALT).digest()
ks = b''.join(hmac.new(key, n.to_bytes(2, 'big') + c.to_bytes(4, 'big'), hashlib.sha256).digest()
              for c in range(len(body) // 32 + 1))
```

### 4. Solve the notes
Each note is JSON with a description, evidence and an exact answer format.

| Note | Puzzle | How solved |
|---|---|---|
| 1 | two degree-7 polynomials, unordered value pairs | Berlekamp-Welch on `f+g`, interpolate `f*g`, square root of `S^2 - 4M` |
| 2 | 158 whitened, RLE and XOR-delta fragments | try both header layouts, keep CRC-valid ones, DFS the parent chain |
| 3 | DSSS radio samples | brute force offset, code, polarity, timing; Hamming(7,4); CRC picks the real frame |
| 4 | Huffman code with 4 lengths erased and 2 bursts | 24 length orders times burst positions, check length and CRC32 |
| 5 | 6-dim affine map over GF(31) with channel shuffle | majority vote the shuffle, RANSAC per channel, undo the chaining |
| 6 | noisy 20-bit affine map over GF(2) | RANSAC each output bit, invert, run the capture back |
| 7 | note 1 with a hidden prime and disguised x | find the prime in [65000, 66000], fit gain and bias by consensus |
| 8 | 55-node phase mesh mod 257 | majority vote via the anchor, then re-vote until stable |
| 9 | unknown prefix-free dictionary | backtrack over the examples' possible cuts |
| 10 | postfix programs with unknown operators | try all 720 operator assignments against calibration |
| 11 | faulty affine map over F257 | RANSAC per channel, invert |
| 12 | `m^e` mod 65537 per channel | discrete logs are easy since `p - 1 = 2^16` |
| 13 | quadratic roots with tags | pick the root that fits both tags, then CRT |
| 14 | Mobius map over F257 | linearise to `ax + b - dy = cxy`, RANSAC |
| 15 | degree-9 roots over F1000003 | evaluate all values with numpy |
| 16 | RAID-5 shards | missing block is the XOR of the rest |
| 17 | 32-bit affine map, 17 faults | note 6 solver unchanged |
| 18 | bit permutation and mask over Hamming(7,4) | match bits by majority, Hamming-correct |
| 19 | homography with up to 5 bad points | RANSAC on 4-point subsets, exact arithmetic, brute force the grid |
| 20 | big-integer `cell[i] += c*cell[j]^2` program | reverse the operations |
| 21 | erasure-coded stripes over F257 | interpolate from the 7 surviving lanes |
| 22 | flag | plaintext of the note |

Solver: all `python` blocks in `writeup/The_Vaccine_Courier.txt`, pasted in order into one `solve.py` (the write-up gives a one-line command that does this). It needs numpy and sympy.

### Traps
- The 100 points are misleading. There are 26 puzzles to solve (5 records and 21 notes), and the notebook only opens in order.
- Note 2 has decoy fragments that collide on the parent tag byte on purpose. Only the terminal CRC and archive SHA-256 decide.
- Note 3 also has decoy frames. Only the real one ends with a valid CRC32 of its first 32 characters.
