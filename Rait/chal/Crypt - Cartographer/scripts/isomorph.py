# Alphabet-agnostic scan: which (inner transform, encoding) gives a digit stream whose equality pattern
# matches the ciphertext's?  A fixed substitution alphabet preserves "digit i == digit j" exactly.
import sys, os
sys.stdout.reconfigure(encoding='utf-8')
here = os.path.dirname(os.path.abspath(__file__))
ct = open(os.path.join(here, '..', 'extracted', 'cartographer', 'cartographer'), encoding='utf-8').read().strip().splitlines()[-1].strip()

def same_pattern(digits, sym):
    """digits[i]==digits[j] <=> sym[i]==sym[j] over the known positions (None = unknown)."""
    seen_d, seen_s = {}, {}
    for d, s in zip(digits, sym):
        if d is None: continue
        if seen_d.setdefault(d, s) != s or seen_s.setdefault(s, d) != d: return False
    return True

def radix_digits(b, N):
    n = int.from_bytes(b, 'big'); out = []
    while n: n, r = divmod(n, N); out.append(r)
    return out[::-1]

def known_prefix(fn):
    """Digits common to the lowest and highest completion of the crib (i.e. fixed by the crib alone)."""
    lo, hi = fn(0x00), fn(0xff)
    if lo is None or hi is None or len(lo) != len(hi): return None
    k = 0
    while k < len(lo) and lo[k] == hi[k]: k += 1
    return lo[:k]

def bits_digits(b, w, lsb=False):
    bits = ''.join(format(x, '08b')[::-1] if lsb else format(x, '08b') for x in b)
    return [int(bits[i:i+w][::-1] if lsb else bits[i:i+w], 2) for i in range(0, len(bits) - w + 1, w)]

crib = b'RAITCTF{'
rot = lambda s, k: bytes(((c - 65 + k) % 26 + 65) if 65 <= c <= 90 else ((c - 97 + k) % 26 + 97) if 97 <= c <= 122 else c for c in s)
transforms = {'id': lambda s: s, 'atbash': lambda s: bytes((155 - c) if 65 <= c <= 90 else (219 - c) if 97 <= c <= 122 else c for c in s),
              'rot47': lambda s: bytes(33 + (c - 33 + 47) % 94 if 33 <= c <= 126 else c for c in s)}
transforms.update({f'rot{k}': (lambda k: lambda s: rot(s, k))(k) for k in range(1, 26)})
transforms.update({f'xor{k:02x}': (lambda k: lambda s: bytes(c ^ k for c in s))(k) for k in range(1, 256)})

hits = 0
for direction, sym in [('fwd', ct), ('rev', ct[::-1])]:
    for tname, T in transforms.items():
        c = T(crib)
        # radix-N big integer, flag length L chosen so the result has exactly 58 digits
        for N in range(37, 95):
            for L in range(20, 60):
                fn = lambda fill: (lambda d: d if len(d) == 58 else None)(radix_digits(c + bytes([fill]) * (L - len(c)), N))
                kp = known_prefix(fn)
                if kp and len(kp) >= 6 and same_pattern(kp, sym):
                    print('HIT radix', N, 'len', L, tname, direction, 'known digits', len(kp)); hits += 1
        # fixed-width bit packing (base64 = 6, base32 = 5, MSB and LSB first), crib at start
        for w in (5, 6):
            for lsb in (False, True):
                d = bits_digits(c, w, lsb)
                if len(d) >= 6 and same_pattern(d, sym):
                    print('HIT bits', w, 'lsb' if lsb else 'msb', tname, direction, d); hits += 1
print('hits:', hits)

# crib anywhere: the 6/5-bit groups fully inside the crib are fixed; place them at their digit index
def placed(c, off, w):
    bits = '?' * (8 * off) + ''.join(format(x, '08b') for x in c)
    return [None if '?' in bits[i:i+w] else int(bits[i:i+w], 2) for i in range(0, len(bits) - w + 1, w)]
mid = 0
for tname, T in transforms.items():
    c = T(crib)
    for w in (5, 6):
        for off in range(0, 50):
            d = placed(c, off, w)
            if len(d) <= len(ct) and sum(x is not None for x in d) >= 6 and same_pattern(d, ct):
                print('HIT crib offset', off, 'bytes, width', w, tname); mid += 1
print('mid-message hits:', mid)
