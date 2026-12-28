from drv import *
import itertools,numpy as np
from scipy.optimize import milp,LinearConstraint,Bounds
a,b=load(17);a=a['observations.json'];b=b['seating.json']
ix={}
for i,(u,v) in enumerate(a['edges']):ix[u,v]=ix[v,u]=i
n=len(a['edges']);I=a['itineraries'];m=len(I);M=np.zeros((m,n));r=np.array([t for _,t in I],float)
for k,(p,_) in enumerate(I):
    for e in zip(p,p[1:]):M[k,ix[e]]+=1
q=milp(np.r_[np.zeros(n),np.ones(m)],constraints=[LinearConstraint(np.hstack([M,-np.eye(m)]),ub=r),LinearConstraint(np.hstack([M,np.eye(m)]),lb=r)],bounds=Bounds(np.r_[np.full(n,2),np.zeros(m)],np.r_[np.full(n,41),np.full(m,1e4)]))
x=np.round(q.x[:n]);print((abs(M@x-r)>.5).sum())
A1=','.join(str(int(v)) for v in x)
S=[];N=b['names']
def ok(c,p):
    x,y,v=p[c['a']],p[c['b']],c['value'];d=abs(x-y);k=c['kind']
    return d==v if k=='distance' else x<y if k=='before' else d%2==v if k=='parity' else d>=v
def rec(p,s):
    if s==len(N):S.append(','.join(sorted(p,key=p.get)));return
    for z in N:
        if z not in p:
            q={**p,z:s}
            if all(ok(c,q) for c in b['constraints'] if z in(c['a'],c['b']) and c['a'] in q and c['b'] in q):rec(q,s+1)
rec({},0);print(len(S))
go(17,[A1,S[0]])
