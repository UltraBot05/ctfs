from a0 import *
from functools import lru_cache
Ly,G,B=H['layers'],H['glyphs'],H['budget'];n=len(Ly)
@lru_cache(None)
def f(l,u,b):
    if l==n:return 0
    return max([r+f(l+1,v,b-c) for p,v,c,r in Ly[l] if p==u and c<=b],default=-10**9)
u,b,t=0,B,'';best=f(0,0,B)
for l in range(n):
    p,v,c,r=min((e for e in Ly[l] if e[0]==u and e[2]<=b and e[3]+f(l+1,e[1],b-e[2])==f(l,u,b)),key=lambda e:e[1])
    t+=G[l][v];u=v;b-=c
print(best,t)
go(1,t)
