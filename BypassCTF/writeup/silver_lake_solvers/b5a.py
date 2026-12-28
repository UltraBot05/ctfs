import json,numpy as np
from collections import Counter
j=json.load(open('w5.json',encoding='utf-8'))['cases'][0]['observations'][0]['json']
I=j['impulses'];T=len(I)
X0,V0=np.meshgrid(np.arange(-150,151),np.arange(-50,51),indexing='ij');X0=X0.ravel();V0=V0.ravel()
res=[]
for base in (0,1):
 for d in range(j['divisors'][0],j['divisors'][1]+1):
    x=X0.copy();v=V0.copy();P=[]
    for t in range(T):
        v=v+I[t]-np.floor_divide(x,d);x=x+v;P.append(x)
    P=np.array(P)
    for i in np.nonzero((x==j['final_position'])&(v>=j['final_velocity_bounds'][0])&(v<=j['final_velocity_bounds'][1]))[0]:
        for k in range(j['clock_shifts'][0],j['clock_shifts'][1]+1):
            for g in j['gain_options']:
                try:b=[r['sensor']-g*int(P[r['tick']+k-base,i]) for r in j['readings']]
                except IndexError:continue
                bb,c=Counter(b).most_common(1)[0]
                if c==len(b)-j['corrupt_count'] and abs(bb)<=600:
                    bad=sorted(r['tick'] for r,x_ in zip(j['readings'],b) if x_!=bb)
                    res.append((base,f"{X0[i]},{V0[i]},{d},{v[i]},{k},{g},{bb}|"+','.join(map(str,bad))))
print(res)
