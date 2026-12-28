from drv import *
from collections import Counter
d=json.load(open('p42.json'))['data'];S=Counter({(0,0):1})
for v,c in zip(d['values'],d['costs']):
    n=Counter(S)
    for (a,b),k in S.items():
        if c-b<=d['budget']:n[a+v,b-c]+=k
    S=n
(a,b),k=max(S.items());step(43,[a,-b,k])
