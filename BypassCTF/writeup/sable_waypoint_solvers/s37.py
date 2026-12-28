from drv import *
from modp import solve
import random,collections,numpy as np
from scipy.optimize import linprog
a,b=load(37);a=a['observations.json'];b=b['network.json'];p=a['p'];P=a['probes'];n=len(P[0][0]);M=[];tot=0
for j in range(n):
    best=(0,)
    for _ in range(3000):
        c=solve([x+[1,y[j]] for x,y in random.sample(P,n+1)],p)
        if c:
            k=sum((sum(u*v for u,v in zip(c,x))+c[n]-y[j])%p==0 for x,y in P)
            if k>best[0]:best=(k,c)
            if k>=len(P)-1:break
    M.append(best[1]);tot+=len(P)-best[0]
print('bad cells',tot);o=[]
for t in a['target']:o+=solve([m[:n]+[(z-m[n])%p] for m,z in zip(M,t)],p)
A1=bytes(o).rstrip(b'\0').decode();print(A1)
V=b['nodes'];N=len(V);pm=[collections.Counter(i for l,r in b['label_calibration'] for i in range(N) if l[i]==r[j]).most_common(1)[0][0] for j in range(N)];assert len(set(pm))==N
X=np.array([t['probe'] for t in b['probe_tests']],float);Y=np.array([t['measured'] for t in b['probe_tests']],float);m=len(X);A=np.zeros((N,N),int);w=[]
for j in range(N):
    r=linprog(np.r_[np.zeros(N),np.ones(m)],A_ub=np.block([[X,-np.eye(m)],[-X,-np.eye(m)]]),b_ub=np.r_[Y[:,j],-Y[:,j]],bounds=[(0,1)]*N+[(0,None)]*m)
    v=np.round(r.x[:N]);w.append(int((abs(X@v-Y[:,j])>.5).sum()));A[pm[j]]=v
print(w,(A==A.T).all(),A.trace())
go(37,[A1,','.join(f'{V[i]}>{V[j]}' for i in range(N) for j in range(i+1,N) if A[i,j])+'|'+','.join(map(str,pm))])
