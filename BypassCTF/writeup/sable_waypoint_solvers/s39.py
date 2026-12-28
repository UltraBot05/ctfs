from drv import *
import numpy as np,collections
from functools import lru_cache
a,b=load(39);a=a['cargo.json'];w=a['weights'];n=len(w);inc=[0]*n
for i,j in a['incompatibilities']:inc[i]|=1<<j;inc[j]|=1<<i
@lru_cache(None)
def f(m):
    if not m:return (0,())
    i=(m&-m).bit_length()-1;best=None
    def ext(k,s,W,c,bl):
        nonlocal best
        r=f(m&~s);z=(r[0]+1,(c,)+r[1])
        if best is None or z<best:best=z
        for j in range(k,n):
            if m>>j&1 and not bl>>j&1 and W+w[j]<=a['capacity']:ext(j+1,s|1<<j,W+w[j],c+(j,),bl|inc[j])
    ext(i+1,1<<i,w[i],(i,),inc[i]);return best
c,v=f((1<<n)-1);A1=f'{c}|'+';'.join(','.join(map(str,x)) for x in v);print(A1)
C=b['calibration.json'];pm=[collections.Counter(i for r in C['feature_pairs'] for i in range(8) if r['canonical'][i]==r['sensor_b'][j]).most_common(1)[0][0] for j in range(8)];print(pm)
q=C['quantum'];G=C['gain_calibration'];gb=[(g,o) for g in C['gain_options'] for o in range(C['bias_bounds'][0],C['bias_bounds'][1]+1) if sum((g*r['level']+o)//q*q==r['reading'] for r in G)>=len(G)-C['gain_faults']];print(gb)
A=b['instrument-a.json'];B=b['instrument-b.json']
X=np.array([[1]+r['features'] for r in A['rows']],float);y=np.array([r['reading'] for r in A['rows']],float)
rng=np.random.default_rng(0);M={}
for _ in range(30):
    I=np.argsort(rng.random((20000,len(X))),1)[:,:9];c=np.round(np.linalg.solve(X[I]+0,y[I][...,None])[...,0]);c=c[(abs(c)<=27).all(1)]
    for z in c:
        k=tuple(int(t) for t in z)
        if k not in M:M[k]=int((abs(X@z-y)<.5).sum())
T=sorted(M,key=lambda k:-M[k])[:4];print([(k,M[k]) for k in T])
XB=np.zeros((len(B['rows']),9),int);XB[:,0]=1;FB=np.array([r['features'] for r in B['rows']])
for j,i in enumerate(pm):XB[:,1+i]=FB[:,j]
yb=np.array([r['reading'] for r in B['rows']]);S=[]
for k in T:
    for g,o in gb:
        ok=(g*(XB@np.array(k))+o)//q*q==yb
        print(M[k],g,o,ok.sum())
        if M[k]==len(X)-A['bad_count'] and ok.sum()==len(yb)-B['bad_count']:
            bad=[r['id'] for r,u in zip(A['rows'],abs(X@np.array(k)-y)<.5) if not u]+[r['id'] for r,u in zip(B['rows'],ok) if not u]
            S.append(','.join(map(str,k))+'|'+','.join(map(str,pm))+f'|{g},{o}|'+','.join(sorted(bad)))
print(len(S));go(39,[A1,S[0]])
