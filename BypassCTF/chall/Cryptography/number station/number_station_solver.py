#!/usr/bin/env python3
import sys, json, hashlib, math
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

# Complete prime factorization of the supplied p-1, obtained with GNU factor.
factors = [
    2, 904898101, 2455863073, 3786465197, 3914599631,
    4609161301, 5689296659, 7174665863, 8354868023,
    8579525827, 8712499427, 10288003463, 12819100267,
    14484115433, 15109127641, 15815676271, 17070904247
]

def bsgs(base, target, p, order):
    m = math.isqrt(order) + 1
    table = {}
    v = 1
    for j in range(m):
        table[v] = j
        v = v * base % p
    step = pow(pow(base, m, p), -1, p)
    v = target
    for i in range(m):
        if v in table:
            x = (i*m + table[v]) % order
            assert pow(base, x, p) == target
            return x
        v = v * step % p
    raise ValueError("No logarithm found")

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "beacon.json"
    with open(path) as f:
        q = json.load(f)
    p, g, A = q["p"], q["g"], q["A"]
    n = p - 1
    assert math.prod(factors) == n
    assert all(pow(g, n//r, p) != 1 for r in factors)
    residues = []
    for r in factors:
        k = n // r
        a = bsgs(pow(g, k, p), pow(A, k, p), p, r)
        residues.append(a)
        print(f"x mod {r} = {a}")
    x = sum(a*(n//r)*pow(n//r, -1, r)
            for r,a in zip(factors,residues)) % n
    assert pow(g, x, p) == A
    print("Private exponent:", x)
    print("Public value verified:", pow(g, x, p) == A)
    secret = x.to_bytes((x.bit_length()+7)//8, "big")
    key = hashlib.sha256(secret).digest()[:16]
    print("AES key:", key.hex())
    cipher = Cipher(algorithms.AES(key), modes.CTR(bytes(16)))
    dec = cipher.decryptor()
    flag = dec.update(bytes.fromhex(q["flag_ciphertext"])) + dec.finalize()
    assert flag.startswith(b"BYPASS_CTF{") and flag.endswith(b"}")
    print("Flag:", flag.decode())

if __name__ == "__main__":
    main()
