from a0 import *
from functools import lru_cache
d=json.load(open('w13.json',encoding='utf-8'))['cases'];g=d[0]['observations'][0]['json']
T=g['terminals'];n=len(T);Sy=g['symbols'];LC=g['leaf_costs'];RU=g['rules']
def solve(leaf):
    @lru_cache(None)
    def f(i,j,X):
        if j-i==1:return (LC[X][T[i]],leaf(X,T[i]))
        best=None
        for P,L,R,c in RU:
            if P!=X:continue
            for k in range(i+1,j):
                a,b=f(i,k,L),f(k,j,R);z=(c+a[0]+b[0],f"{X}({a[1]},{b[1]})")
                if best is None or z<best:best=z
        return best
    return f(0,n,g['root'])
cands=[solve(lambda X,t:f"{X}({t})"),solve(lambda X,t:f"{X}(0)"),solve(lambda X,t:X)]
for c in cands:print(c[0],c[1][:80])
json.dump([f"{c}|{s}" for c,s in cands],open('a13_1.json','w'))
