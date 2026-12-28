from drv import *
s={0:(0,1)}
for r in json.load(open('p11.json'))['data']['grid']:
    n={}
    for m in range(1<<len(r)):
        if m&m<<1 or any(m>>i&1 and x is None for i,x in enumerate(r)):continue
        w=sum(x for i,x in enumerate(r) if m>>i&1)
        z=[v for p,v in s.items() if not p&m];b=max(z)[0]
        n[m]=(b+w,sum(c for v,c in z if v==b))
    s=n
b=max(s.values())[0]
step(12,[b,sum(c for v,c in s.values() if v==b)%(10**9+7)])
