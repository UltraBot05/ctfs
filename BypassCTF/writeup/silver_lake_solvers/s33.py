from drv import *
d=json.load(open('p33.json'))['data'];D_,L,V=d['duration'],d['deadline'],d['value'];n=len(D_);best=None
o=sorted(range(n),key=lambda i:L[i])
for m in range(1<<n):
    t=0;ok=1
    for i in o:
        if m>>i&1:
            t+=D_[i]
            if t>L[i]:ok=0;break
    if ok:
        z=(-sum(V[i] for i in range(n) if m>>i&1),t,m)
        if best is None or z<best:best=z
step(34,[-best[0],best[1],best[2]])
