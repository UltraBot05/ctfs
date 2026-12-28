from drv import *
from functools import lru_cache
d=json.load(open('p17.json'))['data'];C=d['classes'];n=len(C);P=[0]*n
for u,v in d['precedence']:P[v]|=1<<u
@lru_cache(None)
def f(m,c):
    if m==(1<<n)-1:return 1
    return sum(f(m|1<<i,C[i]) for i in range(n) if not m>>i&1 and P[i]&m==P[i] and C[i]!=c)
step(18,f(0,-1)%(10**9+7))
