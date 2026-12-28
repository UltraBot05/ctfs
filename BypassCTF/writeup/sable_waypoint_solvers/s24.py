from drv import *
import numpy as np,collections
a,b=load(24);a=a['sensor.json'];b=b['observations.json']
I=a['impulses'];S=[]
rg=lambda k:np.arange(a[k][0],a[k][1]+1)
X0,V0=map(np.ravel,np.meshgrid(rg('initial_x_bounds'),rg('initial_v_bounds')))
rd=a['readings'];n=len(rd)
for d in rg('divisors'):
    x,v=X0.astype(np.int64),V0.astype(np.int64);H=[]
    for u in I:v=v+u-x//d;x=x+v;H.append(x)
    H=np.array(H);ok=(x==a['final_position'])&(abs(v)<=460)
    for i in np.where(ok)[0]:
        for k in rg('clock_shifts'):
            if not all(0<=r['tick']+k<len(I) for r in rd):
                pass
            for g in a['gain_options']:
                c=collections.Counter(int(r['sensor']-g*H[r['tick']+k,i]) for r in rd if 0<=r['tick']+k<len(I)).most_common(1)[0]
                if c[1]>=n-a['corrupt_count'] and abs(c[0])<=600:
                    bad=sorted(r['tick'] for r in rd if not(0<=r['tick']+k<len(I)) or r['sensor']-g*H[r['tick']+k,i]!=c[0])
                    S.append(f"{X0[i]},{V0[i]},{d},{v[i]},{k},{g},{c[0]}|"+','.join(map(str,bad)))
print(S)
R={y:(p,m^17) for y,p,m in b['rows']};al=b['alphabet'];A2=None
for par in (1,0):
    f=[]
    for y in sorted(R):
        p,m=R[y];q=[z^m for z in p];f+=q[::-1] if y%2==par else q
    s=''.join(al[f[i]%32] for i in b['indices']);print(s)
    if hashlib.sha256(s.encode()).hexdigest()==b['answer_sha256']:A2=s
go(24,[S[0],A2])
