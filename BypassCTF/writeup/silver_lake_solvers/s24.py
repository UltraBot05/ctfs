from drv import *
from itertools import combinations
from functools import lru_cache
W=json.load(open('p24.json'))['data']['weights'];n=len(W);X=W+W
@lru_cache(None)
def C(i,j): s=X[i:j];return (sum(s)-30)**2+4*(max(s)-min(s))
b=min((sum(C(s+a,s+b) for a,b in zip((0,)+c,c+(n,))),s,c+(n,)) for s in range(n) for c in combinations(range(1,n),4))
step(25,[b[0],b[1],list(b[2])])
