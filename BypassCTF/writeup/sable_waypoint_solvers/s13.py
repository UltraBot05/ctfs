from drv import *
import itertools,numpy as np
from scipy.optimize import milp,LinearConstraint,Bounds
a,b=load(13);a=a['samples.json'];b=b['projection.json']
R=a['rows'];X=np.array([r['features'] for r in R],float);y=np.array([r['output'] for r in R],float);rng=np.random.default_rng(1);n=len(R);S=[]
for i,j in itertools.combinations(range(6),2):
    M=np.column_stack([np.ones(n),X,X[:,i]*X[:,j]])
    I=np.argsort(rng.random((3000,n)),1)[:,:8];A=M[I];ok=abs(np.linalg.det(A))>1e-3
    c=np.round(np.linalg.solve(A[ok],y[I[ok]][...,None])[...,0]);c=c[(abs(c)<=15).all(1)]
    if not len(c):continue
    g=(abs(c@M.T-y)<.5);k=g.sum(1).argmax()
    if g[k].sum()>=n-a['corrupt_rows']:S.append((i,j,c[k].astype(int),g[k]))
print(len(S));i,j,c,g=S[0];assert c[-1]
A1=f'{i},{j}|'+','.join(map(str,c))+'|'+','.join(sorted(r['id'] for r,o in zip(R,g) if not o))
W,H=b['width'],b['height'];E=b['measurements'];N=W*H;m=len(E)
M=np.array([e['mask'] for e in E],float);r=np.array([e['reading'] for e in E],float)
T=np.array([[k//W==i for k in range(N)] for i in range(H)]+[[k%W==i for k in range(N)] for i in range(W)],float);tt=np.array(b['row_totals']+b['column_totals'])
B=150
cons=[LinearConstraint(np.hstack([T,np.zeros((len(T),m))]),tt,tt),LinearConstraint(np.hstack([M,-B*np.eye(m)]),ub=r),LinearConstraint(np.hstack([M,B*np.eye(m)]),lb=r)]
# L1 first
q=milp(np.r_[np.zeros(N),np.ones(m)],constraints=[cons[0],LinearConstraint(np.hstack([M,-np.eye(m)]),ub=r),LinearConstraint(np.hstack([M,np.eye(m)]),lb=r)],integrality=np.r_[np.ones(N),np.zeros(m)],bounds=Bounds(0,np.r_[np.full(N,b['max_cell']),np.full(m,500)]),options={'time_limit':200})
x=np.round(q.x[:N]);bad=[e['id'] for e,v in zip(E,abs(M@x-r)) if v>.5];print(q.status,len(bad),(T@x==tt).all())
assert len(bad)==b['faults']
go(13,[A1,''.join(str(int(v)) for v in x)+'|'+','.join(sorted(bad))])
