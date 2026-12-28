from drv import *
import numpy as np
a,b=load(7);a=a['inventory.json'];b=b['itinerary.json']
I=a['items'];M1,M2=0x9E3779B97F4A7C15,0xC2B2AE3D27D4EB4F;U=1<<64
key=lambda m,f,cc:(m*M1+f*M2+sum(c*pow(0x100000001B3,k+3,U) for k,c in enumerate(cc)))%U
def sums(L):
    s=np.zeros(1,np.uint64)
    for i in L:s=np.concatenate([s,s+np.uint64(key(i['mass'],i['flux'],[int(k==i['class']) for k in range(5)]))])
    return s
h=len(I)//2;A,B=sums(I[:h]),sums(I[h:]);t=np.uint64(key(a['total_mass'],a['total_flux'],a['class_counts']))
o=np.argsort(B);w=t-A;p=np.searchsorted(B,w,sorter=o);p[p==len(B)]=0;hit=np.where(B[o[p]]==w)[0];S=[]
for u in hit:
    v=int(o[p[u]]);s=[I[i] for i in range(h) if u>>i&1]+[I[h+i] for i in range(len(I)-h) if v>>i&1]
    if sum(i['mass'] for i in s)==a['total_mass'] and sum(i['flux'] for i in s)==a['total_flux']:S.append(sorted(i['id'] for i in s))
print(len(S))
C=b['costs'];n=len(C);pre=[0]*n
for x,y in b['precedence']:pre[y]|=1<<x
from functools import lru_cache
full=(1<<n)-1
@lru_cache(None)
def f(m,u):
    if m==full:return (0,(u,)) if u==n-1 else None
    r=None
    if u==n-1:return None
    for v in range(n):
        if not m>>v&1 and C[u][v] is not None and pre[v]&~m==0:
            q=f(m|1<<v,v)
            if q:
                z=(q[0]+C[u][v],(u,)+q[1])
                if r is None or z<r:r=z
    return r
r=f(1,0)
go(7,[','.join(S[0]),f"{r[0]}|"+','.join(map(str,r[1]))])
