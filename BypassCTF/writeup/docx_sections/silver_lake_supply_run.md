# Silver Lake Supply Run
category: Miscellaneous
points:
author:
file: Silver_Lake_Supply_Run.txt
flag: BYPASS_CTF{0n3_m0r3_m1l3_83f0r3_d4wn}
full: writeup/Silver_Lake_Supply_Run_Writeup.txt
solver: writeup/silver_lake_solvers

## Description
The handout is a single JSON file, Silver_Lake_Supply_Run.txt, holding one plaintext puzzle, 43 encrypted dockets and a sealed archive.

## Solution
### Overview
The file is a hash chain of algorithm puzzles. The answer to each docket is the key that decrypts the next one, and every page carries the SHA256 of its plaintext, so a wrong answer is caught at once. After 43 dockets the last page gives a token that unseals an archive with a second chain of 19 records. The last record is the flag. Our solvers are in `writeup/silver_lake_solvers/`: copy the handout there as `ch.json`, run `s1.py` to `s43.py` in order, then `a0.py`, `a1.py` and `b1.py` to `b18.py`. Each script writes the next page as `pN.json` or `wN.json`.

### 1. Decrypt a docket
The register at the top of the file states the scheme. The key is SHA256 of the previous answer serialised as compact JSON. The keystream is BLAKE2s keyed with that key over `nonce || counter`, in 32-byte blocks. `drv.py` does this and checks the digest.

```
k = sha256(json.dumps(res, separators=(',',':')).encode()).digest()
s = b''.join(blake2s(nonce + i.to_bytes(4,'big'), key=k).digest()
             for i in range(len(c)//32 + 1))
p = bytes(a ^ b for a, b in zip(c, s))
ok = sha256(p).hexdigest() == r['digest']
```

The answer has to match the expected JSON exactly, list layout and number types included, or the hash differs.

### 2. Solve the 43 dockets
Each docket is a classic optimisation or counting problem with a small input. W01 is two couriers walking a grid in lockstep (answer `[537,4]`), W02 a tree knapsack (`[689,64]`), W03 a Dijkstra with fuel and a voucher (`[3,4]`). Others include edit distance with counts, a spanning tree with exactly 4 red edges, min-cost flow, an absorbing Markov chain with exact fractions, Grundy values, a marked Hamiltonian cycle, offline connectivity and a 3-median on a tree. We wrote one short script per docket (`s1.py` to `s43.py`). W43 asks for the 5 cheapest simple paths, and its page 44 is the ASCII archive token.

### 3. Unseal the archive
The archive key is SHA256 of the token. The stream is HMAC-SHA256 over `nonce || u32be counter`. XOR, then zlib-inflate, gives a 129686-byte text whose SHA256 matches the descriptor. `s43.py` does this and saves it as `archive.txt`, which `a0.py` reads.

### 4. Get the dispatch token
Line 1 of the archive is a 57-layer dispatch graph with a budget of 228. `a1.py` finds the maximum reward within budget with a memoised DP, breaks ties by the lexicographically smallest node path, and reads the destination glyph of each layer. That gives `DISPATCH-49B3DB2155283054E44965D0376B2853CB38D65D00662998`.

### 5. Walk the 19 records
Each remaining line is `seq|base85 body`. The stream is SHAKE256 of `'WS' || u32be(seq) || prev`, where `prev` is the previous record's answers joined by newlines. XOR and inflate.

```
s = shake_256(b'WS' + n.to_bytes(4,'big') + prev.encode()).digest(len(c))
p = zlib.decompress(bytes(a ^ b for a, b in zip(c, s)))
```

Each record holds two puzzles (`b1.py` to `b18.py`). Examples: R2 polyomino exact cover plus an itinerary with precedence, R3 an 11-site quadratic assignment by branch and bound, R10 Reed-Solomon over F65537 with RANSAC plus an order-11 recurrence, R13 weighted CYK plus a 24x24 nonogram with erased runs, R18 a 34-choose-15 subset by meet in the middle. Record 19's plaintext is the flag.

### Traps
- Conventions decide the hash. R2 wants `x.y` as column.row with IDs sorted, R5 uses 0-based ticks, R12 reads "gap" as distance at least the value. Read each record's wording literally.
- Several records include noisy or faulty data: R10 has one fault per trace, R11 a noisy second emission, R14 noisy probe sums and R15 an S-box that needs RANSAC over GF(2). Plain solving fails there, so we used RANSAC or a mode vote.
