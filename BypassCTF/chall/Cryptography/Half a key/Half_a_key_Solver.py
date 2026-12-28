#!/usr/bin/env python3
"""Recover the RSA factors and decrypt Half a key from leak.json."""
import argparse
import json
from pathlib import Path

from sympy import Matrix, Poly, Rational, symbols
import sympy.polys.matrices.lll as lll_impl
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

# Some SymPy versions compute floor through floating-point conversion.
# Exact division keeps LLL reliable with large RSA integers.
lll_impl.mfloor = lambda value: value.numerator // value.denominator


def recover_prime(N, p0, unknown_bits):
    X = 1 << unknown_bits
    x = symbols("x")
    f = x + p0

    # Coppersmith lattice for a root modulo an unknown factor of N.
    m, t = 4, 4
    polynomials = [
        N**(m-i) * f**i for i in range(m)
    ] + [
        x**j * f**m for j in range(t)
    ]

    # Each row represents the coefficients of g(X*x).
    basis = Matrix([
        [int(Poly(g, x).nth(j)) * X**j for j in range(m+t)]
        for g in polynomials
    ])

    print("[*] Reducing the 8 x 8 lattice...", flush=True)
    reduced = basis.lll(delta=Rational(99, 100))

    # Undo the X scaling and look for the small integer root.
    for row in reduced.tolist():
        coeffs = []
        for j, value in enumerate(row):
            assert int(value) % X**j == 0
            coeffs.append(int(value) // X**j)
        g = Poly(sum(c*x**j for j, c in enumerate(coeffs)), x)

        for root in g.ground_roots():
            if root.q != 1 or not 0 <= root < X:
                continue
            p = p0 + int(root)
            if 1 < p < N and N % p == 0:
                return p

    raise RuntimeError("No valid prime found")


def decrypt(ciphertext, p):
    # RSA-1024 has 512-bit primes. The first 16 bytes form the
    # AES-128 key; the initial CTR counter is sixteen zero bytes.
    key = p.to_bytes(64, "big")[:16]
    cipher = Cipher(algorithms.AES(key), modes.CTR(bytes(16)))
    dec = cipher.decryptor()
    plaintext = dec.update(ciphertext) + dec.finalize()

    # Check the expected format and encryption round trip.
    assert plaintext.startswith(b"BYPASS_CTF{") and plaintext.endswith(b"}")
    enc = cipher.encryptor()
    assert enc.update(plaintext) + enc.finalize() == ciphertext
    print("[+] AES key:", key.hex())
    return plaintext.decode("ascii")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", default="leak.json", type=Path)
    parser.add_argument("--fast", action="store_true",
                        help="Decrypt directly from the known high bits")
    args = parser.parse_args()

    data = json.loads(args.input.read_text())
    N = data["N"]
    p0 = data["p_high_bits_known"]
    k = data["unknown_bits"]
    ciphertext = bytes.fromhex(data["flag_ciphertext"])

    # The supplied high-bit value is already shifted into place.
    assert p0 % (1 << k) == 0

    if args.fast:
        # All bits used by the AES key lie above the missing suffix.
        assert k <= 384
        p = p0
    else:
        p = recover_prime(N, p0, k)
        q = N // p
        assert p*q == N
        d = pow(data["e"], -1, (p-1)*(q-1))
        print("[+] Missing suffix:", p - p0)
        print("[+] p:", p)
        print("[+] q:", q)
        print("[+] RSA factorization verified.")
        print("[+] Private exponent recovered:", d)

    print("[+] Flag:", decrypt(ciphertext, p))


if __name__ == "__main__":
    main()
