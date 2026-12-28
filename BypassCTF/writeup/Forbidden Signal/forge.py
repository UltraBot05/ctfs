# python -I forge.py <transmissions.json>   (standard library only)
import sys, json, os

R = 0xe1 << 120                      # GCM reduction constant, x^128 + x^7 + x^2 + x + 1

def mul(x, y):                       # multiply in GF(2^128), GCM bit order
    z = 0
    for i in range(127, -1, -1):
        if x >> i & 1: z ^= y
        y = y >> 1 ^ (R if y & 1 else 0)
    return z

def power(x, n):
    r = 1 << 127                     # the element 1 in GCM bit order
    while n:
        if n & 1: r = mul(r, x)
        x = mul(x, x); n >>= 1
    return r

def num(b): return int.from_bytes(b, 'big')

def ghash(h, aad, ct):
    pad = lambda b: b + bytes(-len(b) % 16)
    data = pad(aad) + pad(ct) + (8*len(aad)).to_bytes(8, 'big') + (8*len(ct)).to_bytes(8, 'big')
    y = 0
    for i in range(0, len(data), 16): y = mul(y ^ num(data[i:i+16]), h)
    return y

def forge(c1, t1, c2, t2, aad, ct):  # c1, c2: one block each, no AAD, same nonce
    inverse = power(num(c1) ^ num(c2), 2**128 - 2)
    h = power(mul(num(t1) ^ num(t2), inverse), 2**127)      # square root
    s = num(t1) ^ ghash(h, b'', c1)
    assert s == num(t2) ^ ghash(h, b'', c2)
    return h, s, (s ^ ghash(h, aad, ct)).to_bytes(16, 'big')

# known GHASH test vector
hx = bytes.fromhex
assert ghash(num(hx('66e94bd4ef8a2c3b884cfa59ca342b2e')), b'', hx('0388dace60b6a392f328c2b971b2fe78')) == num(hx('f38cbb1ad69223dcc3457ae5b6b0f885'))

# optional: forge against real AES-GCM with random keys
try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
except ImportError:
    print('cryptography not installed, live test skipped')
else:
    for _ in range(20):
        g, n = AESGCM(os.urandom(16)), os.urandom(12)
        def seal(p, a): r = g.encrypt(n, p, a); return r[:-16], r[-16:]
        (c1, t1), (c2, t2), (c, t) = seal(os.urandom(16), b''), seal(os.urandom(16), b''), seal(os.urandom(48), b'some aad')
        assert forge(c1, t1, c2, t2, b'some aad', c)[2] == t
    print('20 forgeries match real AES-GCM')

j = {k: hx(v) for k, v in json.load(open(sys.argv[1])).items()}
assert not j['aad1'] and not j['aad2'] and len(j['ct1']) == len(j['ct2']) == 16
h, s, tag = forge(j['ct1'], j['tag1'], j['ct2'], j['tag2'], j['target_aad'], j['target_ct'])
print('H   %032x\nS   %032x' % (h, s))
print('BYPASS_CTF{%s}' % tag.hex())
