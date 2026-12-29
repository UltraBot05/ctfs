# Direct Cyrillic Vigenere-family decrypts (case kept, 32- or 33-letter alphabet) with candidate keys,
# including the progressive "alphabet itself" key (shift i at position i). Prints readable candidates.
import sys, os
sys.stdout.reconfigure(encoding='utf-8')
here = os.path.dirname(os.path.abspath(__file__))
ct = open(os.path.join(here, '..', 'extracted', 'cartographer', 'cartographer'), encoding='utf-8').read().strip().splitlines()[-1].strip()
A32 = 'абвгдежзийклмнопрстуфхцчшщъыьэюя'; A33 = 'абвгдеёжзийклмнопрстуфхцчшщъыьэюя'
LAT = 'abcdefghijklmnopqrstuvwxyz'
keys = {'progressive': None, 'КАРТОГРАФ': 'картограф', 'МЕТЕЛЬ': 'метель', 'БУРАН': 'буран', 'АЛФАВИТ': 'алфавит',
        'CARTOGRAPHER': 'cartographer', 'BLIZZARD': 'blizzard', 'ALPHABET': 'alphabet', 'BANTAY': 'bantay',
        'PANO': 'Eqiu0cht6486B9WzDGhUJg', 'MCNEWSOCIETYHARDWARE': 'mcnewsocietyhardware', 'PETROL': 'petrol'}
def kval(ch, A):
    ch = ch.lower()
    return A.index(ch) if ch in A else LAT.index(ch) if ch in LAT else int(ch) if ch.isdigit() else 0
for A in (A32, A33):
    for kname, k in keys.items():
        for sign in (-1, 1):
            out = []
            for i, c in enumerate(ct):
                s = i if k is None else kval(k[i % len(k)], A)
                j = (A.index(c.lower()) + sign * s) % len(A); o = A[j]
                out.append(o.upper() if c.isupper() else o)
            print(f'{len(A)} {kname:21} {"-" if sign < 0 else "+"} {"".join(out)}')
