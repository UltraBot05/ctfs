from drv import *
d=json.load(open('p14.json'))['data'];T=0
for c,g in enumerate(d['cooldown']):
    J=sorted(j for j in d['jobs'] if j[3]==c);b=[]
    for i,(s,e,v,_) in enumerate(J):
        b.append(v+max([b[k] for k in range(i) if J[k][1]+g<=s],default=0))
    T+=max(b,default=0)
step(15,T)
