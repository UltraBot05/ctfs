from drv import *
from functools import lru_cache
d=json.load(open('p35.json'))['data'];V=d['values'];n=len(V)
@lru_cache(None)
def f(k,i):
    if k==1:return(sum(V[i:])**2,(n,))
    return min((sum(V[i:j])**2+f(k-1,j)[0],(j,)+f(k-1,j)[1]) for j in range(i+1,n-k+2))
a,b=f(d['k'],0);step(36,[a,list(b)])
