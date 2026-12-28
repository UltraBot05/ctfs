from drv import *
from modp import solve
import numpy as np
a,b=[x['observations.json'] for x in load(29)];p=a['p'];x=np.arange(p,dtype=np.int64);v=np.zeros(p,np.int64)
for c in reversed(a['coefficients']):v=(v*x+c)%p
r=np.where(v==0)[0];print(len(r));q=257;n=17
P=b['probes'];ks=[]
for X,Y in P[:8]:ks.append(solve([[X[(i-j)%n] for j in range(n)]+[Y[i]] for i in range(n)],q))
K=max(ks,key=lambda k:sum(k==z for z in ks));f=lambda X:[sum(K[j]*X[(i-j)%n] for j in range(n))%q for i in range(n)]
print(sum(f(X)==Y for X,Y in P),len(P))
o=[]
for t in b['target']:o+=solve([[K[(i-j)%n] for j in range(n)]+[t[i]] for i in range(n)],q)
go(29,[','.join(map(str,r)),bytes(o).rstrip(b'\0').decode()])
