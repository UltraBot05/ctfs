from drv import *
from itertools import combinations
d=json.load(open('p8.json'))['data'];E=d['edges'];best=None
for s in combinations(range(len(E)),8):
    if sum(E[i][3] for i in s)!=d['red_required']: continue
    p=list(range(9));ok=1
    for i in s:
        a,b=p[E[i][0]],p[E[i][1]]
        if a==b: ok=0;break
        p=[b if x==a else x for x in p]
    if ok:
        x=[sum(E[i][2] for i in s),list(s)]
        if best is None or x<best:best=x
step(9,best)
