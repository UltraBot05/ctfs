from drv import *
d=json.load(open('p7.json'))['data']
s={0:(0,[])}
for D_,p,f,h,l in zip(d['demand'],d['unit_price'],d['setup'],d['holding'],d['limit']):
    n={}
    for k,(c,o) in s.items():
        for q in range(l+1):
            if k+q<=d['capacity'] and k+q>=D_:
                e=k+q-D_;x=(c+p*q+(f if q else 0)+h*e,o+[q])
                if e not in n or x<n[e]:n[e]=x
    s=n
step(8,list(s[0]))
