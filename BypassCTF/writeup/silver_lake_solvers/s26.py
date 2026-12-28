from drv import *
d=json.load(open('p26.json'))['data'];n=d['nodes'];E=[]
for u,v,c,w in d['arcs']:E+=[[u,v,c,w],[v,u,0,-w]]
T=0
for _ in range(d['requested']):
    D_=[0]+[10**9]*(n-1);p=[None]*n
    for _ in range(n):
        for i,(u,v,c,w) in enumerate(E):
            if c and D_[u]+w<D_[v]:D_[v]=D_[u]+w;p[v]=i
    T+=D_[n-1];v=n-1
    while v:i=p[v];E[i][2]-=1;E[i^1][2]+=1;v=E[i][0]
step(27,T)
