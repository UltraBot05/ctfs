from drv import *
import collections,numpy as np
from scipy.optimize import linprog
a,b=load(27);a=a['observations.json'];b=b['phase-mesh.json']
C=a['constraints'];N=sorted({x for c in C for x in c[:2]});ix={x:i for i,x in enumerate(N)};n,m=len(N),len(C)
A=np.zeros((m,n));d=np.array([c[2] for c in C],float)
for k,c in enumerate(C):A[k,ix[c[1]]]+=1;A[k,ix[c[0]]]-=1
r=linprog(np.r_[np.zeros(n),np.ones(m)],A_ub=np.block([[A,-np.eye(m)],[-A,-np.eye(m)]]),b_ub=np.r_[d,-d],bounds=[(0,0)]+[(None,None)]*(n-1)+[(0,None)]*m)
x=np.round(r.x[:n]);print('bad',(abs(A@x-d)>.5).sum(),'distinct',len(set(x))==n)
A1=None
for s in (1,-1):
    q=','.join(sorted(N,key=lambda z:s*x[ix[z]]));k=hashlib.sha256(q.encode()).hexdigest()==a['answer_sha256'];print(s,k)
    if k:A1=q
p=b['modulus'];D={}
for e in b['readings']:D[e['a'],e['b']]=e['delta'];D[e['b'],e['a']]=-e['delta']%p
V=b['nodes'];r0,ph=b['anchor'];P={r0:ph}
for v in V:
    if v!=r0:P[v]=collections.Counter([(ph+D[r0,v])%p]+[(ph+D[r0,k]+D[k,v])%p for k in V if k not in(r0,v)]).most_common(1)[0][0]
for _ in range(9):
    for v in V:
        if v!=r0:P[v]=collections.Counter((P[k]+D[k,v])%p for k in V if k!=v).most_common(1)[0][0]
bad=sorted(e['id'] for e in b['readings'] if (P[e['b']]-P[e['a']]-e['delta'])%p);print(len(bad))
go(27,[A1,','.join(str(P[v]) for v in V)+'|'+','.join(bad)])
