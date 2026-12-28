from drv import *
import numpy as np,itertools
a,b=load(15);a=a['polygon.json'];b=b['observations.json'];n=a['vertices'];W=a['diagonal_cost']
D={}
for L in range(1,n):
    for i in range(n-L):
        j=i+L
        if L==1:D[i,j]=(0,());continue
        own=() if L==n-1 else ((i,j),);w=0 if L==n-1 else W[i][j]
        c=min(D[i,k][0]+D[k,j][0] for k in range(i+1,j))
        D[i,j]=min((c+w,tuple(sorted(D[i,k][1]+D[k,j][1]+own))) for k in range(i+1,j) if D[i,k][0]+D[k,j][0]==c)
c,d=D[0,n-1];assert len(d)==n-3
A1=f'{c}|'+','.join(f'{i}-{j}' for i,j in d)
P=np.array(b['unlabelled']);PS=set(map(tuple,b['unlabelled']));B=np.array([r[1:] for r in b['base']]);best=(0,)
S=[s*k for s in(1,-1) for k in range(2,7)]
for ax in((0,1),(1,0)):
    for sc in itertools.product(S,S):
        Q=B[:,ax]*np.array(sc);u,k=np.unique((P[:,None]-Q[None]).reshape(-1,2),axis=0,return_counts=True);m=k.argmax()
        if k[m]>best[0]:best=(int(k[m]),ax,sc,sorted(b['base'][i][0] for i in range(len(B)) if tuple((Q[i]+u[m]).tolist()) in PS))
print(best)
go(15,[A1,','.join(best[3])])
