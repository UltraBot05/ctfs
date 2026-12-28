from a0 import *
import numpy as np,random
from collections import Counter
random.seed(2)
d=json.load(open('w14.json',encoding='utf-8'))['cases'];j=d[0]['observations'][0]['json'];V=j['nodes'];n=len(V)
perm=Counter(tuple(c.index(x) for x in e) for c,e in j['label_calibration']).most_common(2);print([x[1] for x in perm]);perm=perm[0][0]
P=np.array([t['probe'] for t in j['probe_tests']],float);M=np.array([t['measured'] for t in j['probe_tests']])
A=np.zeros((n,n),int)
for k in range(n):
    y=M[:,k];best=None
    for _ in range(3000):
        S=random.sample(range(len(P)),n)
        try:x=np.linalg.solve(P[S],y[S])
        except np.linalg.LinAlgError:continue
        x=np.rint(x).astype(int)
        if not set(x)<= {0,1}:continue
        bad=int((P.astype(int)@x!=y).sum())
        if bad<=j['max_corrupt_per_channel']:best=x;break
    A[perm[k]]=best
print('symmetric',(A==A.T).all(),'diag',A.diagonal().sum())
a1=','.join(f"{V[i]}>{V[k]}" for i in range(n) for k in range(i+1,n) if A[i,k])+'|'+','.join(map(str,perm))
g=d[1]['observations'];G=g[0]['json'];Nw=g[1]['json'];sched={}
for x in G['gates']:
    s=[(p,a,sp) for p in range(G['period_range'][0],G['period_range'][1]+1) for a in range(p) for sp in range(1,p) if sum(((t-a)%p<sp)!=bool(o) for t,o in x['observations'])==x['faults']]
    assert len(s)==1,(x['gate'],s);sched[x['gate']]=s[0]
gs=';'.join(f"{k}:{p},{a},{s}" for k,(p,a,s) in sorted(sched.items()));print(gs)
E=Nw['edges'];out={}
for e in E:out.setdefault(e[1],[]).append(e)
start,end=Nw['nodes'][0],Nw['nodes'][-1];c1,c2=Nw['checkpoints'];res=[]
def dfs(u,t,en,rk,path,eds):
    if u==end:
        if c1 in path and c2 in path and len({e[7] for e in eds})==4:
            toll=sum(e[3] for e in eds)+Nw['change_fee']*sum(a[7]!=b[7] for a,b in zip(eds,eds[1:]))
            i1=path.index(c1);vc=[e for e in eds[i1:] if e[7]==Nw['permit_color']]
            if vc:
                ve=min(vc,key=lambda e:(-min(e[3],Nw['permit_discount']),e[0]))
                res.append((toll-min(ve[3],Nw['permit_discount']),t,path[:],ve[0]))
        return
    for e in out.get(u,[]):
        p,a,s=sched[e[8]];d0=t
        while (d0-a)%p>=s:d0+=1
        ar=d0+e[4]
        if ar>Nw['deadline'] or en+e[5]>Nw['energy'] or rk+e[6]>Nw['risk']:continue
        path.append(e[2]);eds.append(e);dfs(e[2],ar,en+e[5],rk+e[6],path,eds);path.pop();eds.pop()
dfs(start,0,0,0,[start],[])
print(len(res));res.sort(key=lambda r:(r[0],r[1],r[2],r[3]));print(res[:3])
c,t,pth,ve=res[0];a2=f"{gs}|{'>'.join(pth)}|{ve}|{c}|{t}";print(a1);print(a2)
go(15,[a1,a2])
