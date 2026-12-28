#!/usr/bin/env python3
"""VANTAGE CTF solver: known 16-byte header, no key recovery needed.

Place this file next to cipher.py and output.txt, then run:
    python3 vantage_solve.py
"""

from pathlib import Path
import importlib.util
import re

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("vantage_cipher", ROOT / "cipher.py")
vantage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vantage)

capture = (ROOT / "output.txt").read_text()
nonce = bytes.fromhex(re.search(r"nonce\s*=\s*([a-fA-F0-9]+)", capture).group(1))
ciphertext = bytes.fromhex(re.search(r"cipher\s*=\s*([a-fA-F0-9]+)", capture).group(1))
known_header = b"vantage-markets:"
assert len(known_header) == 16

# C0 XOR P0 reveals the first 16 keystream bytes.
known_keystream = bytes(c ^ p for c, p in zip(ciphertext[:16], known_header))

# Because all layers are affine, E_K(X) XOR E_K(Y)
# equals E_0(X) XOR E_0(Y) for *any* secret key K.
zero_key = bytes(16)
baseline_first = vantage.keystream_block(zero_key, nonce, 0)
plaintext = bytearray()

for counter, offset in enumerate(range(0, len(ciphertext), 16)):
    baseline_current = vantage.keystream_block(zero_key, nonce, counter)
    keystream = bytes(a ^ b ^ c for a, b, c in zip(
        known_keystream, baseline_first, baseline_current
    ))
    plaintext.extend(
        c ^ k for c, k in zip(ciphertext[offset:offset + 16], keystream)
    )

assert plaintext.startswith(known_header)
print(plaintext.decode("ascii"))
flag = re.search(rb"BYPASS_CTF\{[^}]+\}", plaintext)
assert flag, "No flag found"
print("Flag:", flag.group().decode("ascii"))
