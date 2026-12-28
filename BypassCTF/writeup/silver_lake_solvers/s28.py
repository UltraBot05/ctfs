from drv import *
from itertools import product
P=10**9+7;d=json.load(open('p28.json'))['data'];F=d['forbidden'];L=d['length']
bad=lambda s:any(f in s for f in F)
S=[''.join(x) for x in product(d['alphabet'],repeat=3) if not bad(''.join(x))]
M=[[sum(s+c==s[0]+t and not bad(s+c) for c in d['alphabet']) for t in S] for s in S]
v=[1]*len(S);e=L-3
while e:
    if e&1:v=[sum(a*b for a,b in zip(r,v))%P for r in M]
    M=[[sum(a*b for a,b in zip(r,c))%P for c in zip(*M)] for r in M];e>>=1
step(29,sum(v)%P)
