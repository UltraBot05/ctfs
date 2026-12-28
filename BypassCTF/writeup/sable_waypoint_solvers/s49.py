from drv import *
from modp import solve
import random
b,a=load(49);b=b["foundry.json"];a=a["observations.json"]
p=a["p"];P=a["probes"];n=len(P[0][0]);M=[];tot=0
for j in range(n):
    best=(0,)
    for _ in range(3000):
        c=solve([x+[1,y[j]] for x,y in random.sample(P,n+1)],p)
        if c:
            k=sum((sum(u*v for u,v in zip(c,x))+c[n]-y[j])%p==0 for x,y in P)
            if k>best[0]:best=(k,c)
            if k>=len(P)-1:break
    M.append(best[1]);tot+=len(P)-best[0]
print('bad cells',tot);o=[]
for t in a['target']:o+=solve([m[:n]+[(z-m[n])%p] for m,z in zip(M,t)],p)
A1=bytes(o).rstrip(b'\0').decode();print(A1)
AA=A1
W,H=b['width'],b['height'];free={(x,y) for x in range(W) for y in range(H)}-set(map(tuple,b['holes']));O={}
for k,c in b['pieces'].items():
    P=set();an=tuple(b['anchors'][k])
    for t in range(8):
        q=[((-x if t&1 else x),(-y if t&2 else y)) for x,y in c]
        if t&4:q=[(y,x) for x,y in q]
        for u in q:
            z=frozenset((x+an[0]-u[0],y+an[1]-u[1]) for x,y in q)
            if z<=free:P.add(z)
    O[k]=P
S=[]
def rec(f,O,s):
    if not O:
        if not f:S.append(s)
        return
    k=min(O,key=lambda k:len(O[k]))
    for z in O[k]:
        rec(f-z,{j:[w for w in v if not w&z] for j,v in O.items() if j!=k},{**s,k:z})
rec(free,O,{});print(len(S))
S0=S[0];go(49,["|".join(f"{k}:"+",".join(f"{x}.{y}" for x,y in sorted(S0[k],key=lambda c:(c[1],c[0]))) for k in sorted(S0)),AA])
