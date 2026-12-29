# Position-dependent test: assume ct = base64(flag) under a Vigenere-family cipher in some alphabet frame.
# Derive the keystream at crib positions and look for structure (short period, progression, themed key).
import sys, os, base64, string
sys.stdout.reconfigure(encoding='utf-8')
here = os.path.dirname(os.path.abspath(__file__))
ct = open(os.path.join(here, '..', 'extracted', 'cartographer', 'cartographer'), encoding='utf-8').read().strip().splitlines()[-1].strip()

U = ''.join(chr(c) for c in range(0x410, 0x430)); L = U.lower()
UE = U[:6] + 'Ё' + U[6:]; LE = UE.lower()
B64 = string.ascii_uppercase + string.ascii_lowercase + string.digits + '+/'
frames = {'U+L': U + L, 'L+U': L + U, 'UE+LE': UE + LE, 'LE+UE': LE + UE,
          'inter': ''.join(a + b for a, b in zip(U, L)), 'interE': ''.join(a + b for a, b in zip(UE, LE))}
pt = base64.b64encode(b'RAITCTF{').decode()[:10]
known = {i: pt[i] for i in range(10)}; known.update({56: 'f', 57: 'Q'})   # '}' -> 'fQ' at the end

themes = ['CARTOGRAPHER', 'BLIZZARD', 'KEY', 'ALPHABET', 'CARTOGRAPHY', 'MAP', 'КАРТОГРАФ', 'МЕТЕЛЬ', 'БУРАН', 'АЛФАВИТ', 'КЛЮЧ', 'КАРТА']
def theme_stream(w, A, n):
    idx = [(A.index(ch) if ch in A else B64.index(ch) if ch in B64 else None) for ch in w]
    return [idx[i % len(idx)] for i in range(n)]

for fname, A in frames.items():
    M = len(A)
    for mode, f in [('c-p', lambda c, p: (c - p) % M), ('c+p', lambda c, p: (c + p) % M), ('p-c', lambda c, p: (p - c) % M)]:
        K = {i: f(A.index(ct[i]), B64.index(ch) % M) for i, ch in known.items()}
        ks = [K[i] for i in range(10)]
        per = [P for P in range(1, 30) if all(K[i] == K[j] for i in K for j in K if i < j and (j - i) % P == 0)]
        diffs = [(ks[i + 1] - ks[i]) % M for i in range(9)]
        th = [w for w in themes if all(theme_stream(w, A if any(ch in A for ch in w) else B64, 58)[i] in (K[i],) for i in K)]
        print(f'{fname:6} {mode} key={ks} end={K[56], K[57]} diffs={diffs} periods<30={per[:5]} themes={th}')
