import random
from common import *
MOD=(1<<128)|0x87
def rev(x): return int(bin(x)[2:].zfill(128)[::-1],2)
def b2e(b): return rev(int.from_bytes(b,'big'))
def e2b(e): return rev(e).to_bytes(16,'big')
def mul(a,b):
    r=0
    while b:
        if b&1: r^=a
        b>>=1; a<<=1
        if a>>128: a^=MOD
    return r
def inv(a):
    r=1; e=(1<<128)-2
    while e:
        if e&1: r=mul(r,a)
        a=mul(a,a); e>>=1
    return r
# polys: list of coeffs low->high
def trim(p):
    while p and p[-1]==0: p.pop()
    return p
def padd(a,b):
    n=max(len(a),len(b)); return trim([(a[i] if i<len(a) else 0)^(b[i] if i<len(b) else 0) for i in range(n)])
def pmul(a,b):
    r=[0]*(len(a)+len(b)-1) if a and b else []
    for i,x in enumerate(a):
        if x:
            for j,y in enumerate(b): r[i+j]^=mul(x,y)
    return trim(r)
def pdivmod(a,b):
    a=a[:]; q=[0]*max(1,len(a)-len(b)+1); il=inv(b[-1])
    while len(a)>=len(b) and a:
        c=mul(a[-1],il); d=len(a)-len(b); q[d]=c
        for i,y in enumerate(b): a[i+d]^=mul(c,y)
        trim(a)
    return trim(q),a
def pmod(a,b): return pdivmod(a,b)[1]
def pgcd(a,b):
    while b: a,b=b,pmod(a,b)
    il=inv(a[-1]); return [mul(x,il) for x in a]
def ppowmod(base,e,m):
    r=[1]; base=pmod(base,m)
    while e:
        if e&1: r=pmod(pmul(r,base),m)
        base=pmod(pmul(base,base),m); e>>=1
    return r
def roots(f):
    # f squarefree with all roots in field assumed after gcd
    x=[0,1]
    xq=x
    for _ in range(128): xq=pmod(pmul(xq,xq),f)
    g=pgcd(f,padd(xq,x))
    out=[]
    def split(g):
        if len(g)==2: out.append(g[0]); return  # monic x+c -> root c
        while True:
            a=[random.getrandbits(128),1]
            t=a; s=a
            for _ in range(127): s=pmod(pmul(s,s),g); t=padd(t,s)
            h=pgcd(g,t) if t else None
            if h and 1<len(h)<len(g): split(h); split(pdivmod(g,h)[0]); return
    if len(g)>1: split(g)
    return out
L=open(R+'02-three-sealed-telegrams/telegrams.txt').read().split('\n\n')
T=[]
for blk in L:
    d=dict(l.split(None,1) for l in blk.strip().splitlines())
    T.append({k:bytes.fromhex(v.strip()) for k,v in d.items()})
def ghash_poly(c):
    bl=[c[i:i+16].ljust(16,b'\0') for i in range(0,len(c),16)]
    bl.append((0).to_bytes(8,'big')+(len(c)*8).to_bytes(8,'big'))
    # GHASH = sum bl[i]*H^(m-i), m=len(bl)
    m=len(bl); p=[0]*(m+1)
    for i,b in enumerate(bl): p[m-i]=b2e(b)
    return p
a,b=T[0],T[2]
f=padd(padd(ghash_poly(a['text']),ghash_poly(b['text'])),[b2e(a['seal'])^b2e(b['seal'])])
il=inv(f[-1]); f=[mul(x,il) for x in f]
for h in roots(f):
    r=drawer('02-three-sealed-telegrams',e2b(h))
    print(e2b(h).hex(), r)
