from drv import *
from functools import lru_cache
d=json.load(open('p18.json'))['data'];W,T=d['weights'],d['types'];n=len(W)
C=lambda i,j:sum(W[i:j])+4*len(set(T[i:j]))+max(W[i:j])
@lru_cache(None)
def f(k,i): return (C(i,n)) if k==1 else min(max(C(i,j),f(k-1,j)) for j in range(i+1,n-k+2))
m=f(6,0);o=[];i=0
for k in range(6,1,-1):
    i=next(j for j in range(i+1,n-k+2) if C(i,j)<=m and f(k-1,j)<=m);o.append(i)
step(19,[m,o+[n]])
