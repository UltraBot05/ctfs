# One auto-scored sweep (accepts only printable output containing RAITCTF{ ... }):
#  A. transposition of the Cyrillic layer -> 64-letter alphabet (incl. keyed) -> base64 decode
#  B. same decode + repeating-key XOR (crib-derived printable key, periods 1..12)
#  C. direct 64-symbol frame (flag itself is the 58-char plaintext) with Vigenere-family keystream analysis
import sys, os, base64, binascii, string, itertools
sys.stdout.reconfigure(encoding='utf-8')
here = os.path.dirname(os.path.abspath(__file__))
ct = open(os.path.join(here, '..', 'extracted', 'cartographer', 'cartographer'), encoding='utf-8').read().strip().splitlines()[-1].strip()
N = len(ct)
U = ''.join(chr(c) for c in range(0x410, 0x430)); L = U.lower()
B64 = string.ascii_uppercase + string.ascii_lowercase + string.digits + '+/'

def keyed(word, base):
    seen = []
    for ch in word + base:
        if ch not in seen: seen.append(ch)
    return ''.join(seen)
alphabets = {'U+L': U + L, 'L+U': L + U, 'inter': ''.join(a + b for a, b in zip(U, L)), 'interLU': ''.join(b + a for a, b in zip(U, L))}
for w in ('КАРТОГРАФ', 'КАРТОГРАФИЯ', 'МЕТЕЛЬ', 'КЛЮЧ'):
    alphabets[f'key-{w}'] = keyed(w, U) + keyed(w.lower(), L)
    alphabets[f'keyLU-{w}'] = keyed(w.lower(), L) + keyed(w, U)
alphabets.update({k + '-rev': v[::-1] for k, v in list(alphabets.items())})

def perms():
    yield 'id', list(range(N)); yield 'reverse', list(range(N))[::-1]
    for r in range(2, 12):                                   # rail fence
        rails = [[] for _ in range(r)]; row, step = 0, 1
        for i in range(N):
            rails[row].append(i); row += step
            if row in (0, r - 1): step = -step
        order = [i for rail in rails for i in rail]
        yield f'rail{r}', order
    for w in range(2, 30):                                   # columnar (read by columns), both directions
        order = [i for c in range(w) for i in range(c, N, w)]
        yield f'col{w}', order
    for a in range(1, N):                                    # affine index maps
        if all(a % p for p in (2, 29)):
            for b in range(N): yield f'aff{a},{b}', [(a * i + b) % N for i in range(N)]
    rows = 2; cols = 29                                      # 2x29 spiral
    grid = [[r * cols + c for c in range(cols)] for r in range(rows)]
    sp = grid[0] + grid[1][::-1]; yield 'spiral2x29', sp

def ok(b):
    try: s = b.decode('ascii')
    except UnicodeDecodeError: return None
    return s if 'RAITCTF{' in s and s.isprintable() else None

def unperm(order):
    # two readings: plaintext[order[i]] = ct[i]  or  plaintext[i] = ct[order[i]]
    a = [''] * N
    for i, j in enumerate(order): a[j] = ct[i]
    return [''.join(a), ''.join(ct[j] for j in order)]

hits = 0; tried = 0
for pname, order in perms():
    for s in unperm(order):
        for aname, A in alphabets.items():
            for rot in range(64):
                b64 = ''.join(B64[(A.index(c) + rot) % 64] for c in s)
                try: raw = base64.b64decode(b64 + '=' * (-len(b64) % 4))
                except binascii.Error: continue
                tried += 1
                r = ok(raw)
                if r: print('HIT A', pname, aname, rot, r); hits += 1
                # B: repeating-key XOR with crib-derived key
                k8 = bytes(x ^ y for x, y in zip(raw, b'RAITCTF{'))
                if all(32 <= x < 127 for x in k8):
                    for P in range(1, 9):
                        key = k8[:P]
                        if all(k8[i] == key[i % P] for i in range(8)):
                            r = ok(bytes(x ^ key[i % P] for i, x in enumerate(raw)))
                            if r: print('HIT B', pname, aname, rot, key, r); hits += 1
print('A/B decodes tried:', tried, 'hits:', hits)

# C: direct frame; plaintext alphabets of 64 symbols that contain the flag charset
P64 = {'Aa0{}': string.ascii_uppercase + string.ascii_lowercase + string.digits + '{}',
       'Aa0_}': string.ascii_uppercase + string.ascii_lowercase + string.digits + '_}',
       'Aa0{_': string.ascii_uppercase + string.ascii_lowercase + string.digits + '{_',
       'aA0{}': string.ascii_lowercase + string.ascii_uppercase + string.digits + '{}',
       'koi7': ''.join(chr(c) for c in range(0x40, 0x80))}
crib = 'RAITCTF{'
for pn, PA in P64.items():
    if not all(ch in PA for ch in crib + '}'): continue
    for aname, A in alphabets.items():
        for mode in ('c-p', 'c+p', 'p-c'):
            f = {'c-p': lambda c, p: (c - p) % 64, 'c+p': lambda c, p: (c + p) % 64, 'p-c': lambda c, p: (p - c) % 64}[mode]
            k = [f(A.index(ct[i]), PA.index(crib[i])) for i in range(8)] + [f(A.index(ct[-1]), PA.index('}'))]
            d = [(k[i + 1] - k[i]) % 64 for i in range(7)]
            per = [P for P in range(1, 8) if all(k[i] == k[i + P] for i in range(8 - P))]
            if len(set(d)) == 1 or per:
                # full decrypt under the detected structure
                step = d[0] if len(set(d)) == 1 else None
                out = []
                for i, c in enumerate(ct):
                    ki = (k[0] + step * i) % 64 if step is not None else k[i % per[0]]
                    ci = A.index(c)
                    pi = {'c-p': (ci - ki) % 64, 'c+p': (ki - ci) % 64, 'p-c': (ci + ki) % 64}[mode]
                    out.append(PA[pi])
                print('C structure', pn, aname, mode, 'key', k, 'step', step, 'period', per[:1], ''.join(out))
print('done')
