from drv import *
import itertools,numpy as np
from scipy.optimize import milp,LinearConstraint,Bounds
b,a=load(50);a=a["observations.json"]
ix={}
for i,(u,v) in enumerate(a['edges']):ix[u,v]=ix[v,u]=i
n=len(a['edges']);I=a['itineraries'];m=len(I);M=np.zeros((m,n));r=np.array([t for _,t in I],float)
for k,(p,_) in enumerate(I):
    for e in zip(p,p[1:]):M[k,ix[e]]+=1
q=milp(np.r_[np.zeros(n),np.ones(m)],constraints=[LinearConstraint(np.hstack([M,-np.eye(m)]),ub=r),LinearConstraint(np.hstack([M,np.eye(m)]),lb=r)],bounds=Bounds(np.r_[np.full(n,2),np.zeros(m)],np.r_[np.full(n,41),np.full(m,1e4)]))
x=np.round(q.x[:n]);print((abs(M@x-r)>.5).sum())
A1=','.join(str(int(v)) for v in x)
I=b['budgets.json']['items'];B=b['budgets.json']['budgets'];W=np.array([i['costs'] for i in I]).T;v=np.array([i['value'] for i in I])
def opt(fix):
    lb=np.zeros(len(I));ub=np.ones(len(I))
    for k,q in fix.items():lb[k]=ub[k]=q
    r=milp(-v,constraints=LinearConstraint(W,ub=B),integrality=np.ones(len(I)),bounds=Bounds(lb,ub));return round(-r.fun) if r.success else -1
o=opt({});fix={}
for k in range(len(I)):
    fix[k]=1
    if opt(fix)!=o:fix[k]=0
go(50,[f"{o}|"+",".join(I[k]["id"] for k in fix if fix[k]),A1])
