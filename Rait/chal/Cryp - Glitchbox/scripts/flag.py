"""Decaps with recovered s (s.json) and unbox the flag."""
import json, hashlib
exec(open('analyze.py').read().split("def peel")[0])
s = json.load(open('s.json'))
dkp = b''.join(M.byte_encode(M.ntt([x % Q for x in p]), 12) for p in s)
c = kv['ciphertext']
m = M.pke_decrypt(dkp, c)
Kk, r = M.G(m + M.H(ek))
assert M.pke_encrypt(ek, m, r) == c, "re-encryption check failed"
box = kv['flag_box']
print(bytes(a ^ b for a, b in zip(box, hashlib.shake_256(b"glitchbox|" + Kk).digest(len(box)))).decode())
