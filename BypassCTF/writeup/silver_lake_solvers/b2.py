from a0 import *
from poly import cover
from functools import lru_cache
d=json.load(open('w2.json',encoding='utf-8'))['cases'];f=d[0]['observations'][0]['json']
S=cover(f['width'],f['height'],[tuple(h) for h in f['holes']],f['pieces'],f['anchors']);print('sols',len(S))
s=S[0]
fmt=lambda ks:'|'.join(k+':'+','.join(f'{x}.{y}' for x,y in sorted(s[k],key=lambda c:(c[1],c[0]))) for k in ks)
A=[fmt(sorted(s)),fmt(list(f['pieces']))]
g=d[1]['observations'][0]['json'];C=g['costs'];n=15;P=[0]*n
for a,b in g['precedence']:P[b]|=1<<a
FULL=(1<<n)-1
@lru_cache(None)
def h(m,u):
    if m==FULL:return 0 if u==14 else 10**9
    return min([C[u][v]+h(m|1<<v,v) for v in range(n) if not m>>v&1 and C[u][v] is not None and P[v]&m==P[v] and (v!=14 or m|1<<v==FULL)],default=10**9)
m,u,r=1,0,[0];best=h(1,0)
while m!=FULL:
    v=min(v for v in range(n) if not m>>v&1 and C[u][v] is not None and P[v]&m==P[v] and (v!=14 or m|1<<v==FULL) and C[u][v]+h(m|1<<v,v)==h(m,u))
    m|=1<<v;u=v;r.append(v)
a2=f"{best}|{','.join(map(str,r))}";print(a2)
for a in A:
    if go(3,[a,a2]):break
