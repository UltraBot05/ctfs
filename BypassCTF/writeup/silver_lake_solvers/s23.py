from drv import *
G=[0]
mv=lambda n:[G[n-k] for k in(1,4,7) if k<=n]+[G[a]^G[n-1-a] for a in range(1,n-1)]
for n in range(1,100):
    s=set(mv(n));G.append(next(i for i in range(999) if i not in s))
o=[]
for g in json.load(open('p23.json'))['data']['games']:
    x=0
    for h in g:x^=G[h]
    o.append([x,sum(m==x^G[h] for h in g for m in mv(h))])
step(24,o)
