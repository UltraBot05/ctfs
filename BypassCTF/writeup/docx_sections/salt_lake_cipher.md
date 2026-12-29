# Salt Lake Cipher
category: Cryptography
points: 150
author: jasuskixd
file: Salt_Lake_Cipher.json
flag: BYPASS_CTF{7h3_7ru7h_5urv1v35_7h3_f1r3}
full: writeup/Salt_Lake_Cipher_Writeup.txt

## Description
In the final days of the Firefly hospital, a researcher concealed a confidential report inside an unusual laboratory notebook. The surviving pages contain mathematical observations that appear unrelated, yet each experiment was part of a deliberate sequence. The researcher never wrote the report openly, and the only way to uncover its contents is to understand the experiments they left behind.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The JSON is a chained notebook. The first experiment is in plaintext and every later page is encrypted with a key derived from the previous page's answer. After 44 experiments, a token unseals a zlib archive (an "FC9 instrument dump"). That dump hides a dispatch string, which starts a second chain of 18 folios with two puzzles each. The 19th entry is the flag. That makes 80 math puzzles in total. The `register` object in the JSON states the encryption, so nothing needs guessing.

### 1. Page decryption rule
For each experiment:

```python
key   = sha256(json.dumps(answer, separators=(',', ':'), ensure_ascii=True).encode()).digest()
mask  = b''.join(hmac.new(key, nonce + i.to_bytes(4, 'big'), sha256).digest() for i in ...)
plain = ciphertext XOR mask
assert sha256(plain).hexdigest() == page['digest']
```

The stored digest checks every answer. A wrong value or a wrong serialization (for example `[1, 2]` instead of `[1,2]`) fails the check.

### 2. First experiment (A01)
Seven pairs of 3x3 matrices are given, and exactly five satisfy `B = S*A*S^-1 mod 257` with `S[0][0] = 1`. Multiplying by S on the right gives `B*S - S*A = 0`, which is linear in the nine entries of S. We solved each of the 21 five-pair subsets by Gaussian elimination mod 257 and kept the invertible S that agrees with exactly five pairs: `[1,241,173,170,190,15,158,128,150]`.

### 3. Experiments A02 to A44
These reuse a small set of methods: modular Gaussian elimination, consensus fitting when a stated number of rows are false, polynomial interpolation, Berlekamp-Welch error correction, CRT, baby-step giant-step discrete logs and polynomial gcd. Coefficient lists are constant term first unless a page says otherwise. Our write-up lists the method for each record, and the replay script holds all 44 canonical answers.

### 4. Unseal the archive
After A44, the next page decrypts to an ASCII token, `168da72a...2c4a1c61`. We base64-decoded `sealed_archive.data`, used SHA-256 of the token as the HMAC key with the same counter stream, XORed, and zlib-decompressed. The result matched the descriptor (106681 bytes and its SHA-256).

### 5. Recover the dispatch from FC9
The bench rows are `(a, b, c, result)` with `result = (a*b+c) mod p`. Some rows are false, so the gcd of all differences is 1. The most common pairwise gcd of `a*b+c-result` is `p = 65539`, which 15 of 18 rows agree with. Each of the two streams has affine calibrations for its tags and exports, fitted from point pairs by best agreement. After undoing them, each stream gives samples of `S = P+Q` and `T = P*Q` for two unknown degree-9 polynomials.

### 6. Sum and product to two polynomials
`D = S^2 - 4T = (P-Q)^2`

Taking the polynomial square root R of D gives `P = (S+R)/2` and `Q = (S-R)/2`, because the sum and product fix the pair up to order. We fitted S with Berlekamp-Welch (37 of 44 samples agree) and T on the good rows. The four polynomials, packed as big-endian uint16 in the one of 24 orders whose length prefix and CRC32 match, give `DISPATCH-7273EA76C863A0149C0EB719A07BD38D95FB37F7FB16FD30`.

### 7. Inner archive
Entry i is decrypted with `shake_256(b'AC' + i.to_bytes(4,'big') + previous).digest(n)`, then XOR and zlib. For entry 1, `previous` is the dispatch. After that it is the folio's two string answers joined by a single newline with no trailing newline. The folios cover affine and GF(2) map fitting, Hamming and Huffman decoding, Viterbi, CYK parsing, CRT with faulty channels and similar puzzles. Entry 19 decrypts to the flag.

Solver: the replay script in `writeup/Salt_Lake_Cipher_Writeup.txt` solves A01 and the dispatch from the data and replays the recorded answers for the rest, checking every digest and CRC on the way.

### Traps
- Answers must use the compact JSON serialization. Spaces change the hash.
- Folio answers are strings: separators, padding and case all count.
