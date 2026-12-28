from drv import *
import itertools
from functools import lru_cache
from fractions import Fraction as Fr
a,b=load(25);a=a['schedule.json'];b=b['observations.json']
J,C=a['jobs'],a['crews'];n=len(J);opt=[]
for c,cr in enumerate(C):
    L=[]
    for i,j in itertools.permutations(range(n),2):
        f,g=a['fees'][c][i],a['fees'][c][j]
        if f is None or g is None:continue
        tr=a['initial_travel'][c][i];s=max(J[i]['earliest'],cr['ready']+tr);e=s+J[i]['duration']
        s2=max(J[j]['earliest'],e+a['transfer_time'][i][j]);e2=s2+J[j]['duration']
        if e>J[i]['latest_finish'] or e2>J[j]['latest_finish']:continue
        r=0
        if J[i]['equipment']:r|=(1<<e)-(1<<s)
        if J[j]['equipment']:
            q=(1<<e2)-(1<<s2);assert not r&q;r|=q
        L.append((f+g+a['transfer_fee'][i][j]+tr*a['travel_charge'],i,j,1<<i|1<<j,r))
    opt.append(sorted(L))
@lru_cache(None)
def lb(c,m):
    if c==len(C):return 0
    return min((o[0]+lb(c+1,m|o[3]) for o in opt[c] if not m&o[3]),default=10**9)
best=[10**9,None]
def rec(c,m,r,co,v):
    if co+lb(c,m)>best[0]:return
    if c==len(C):
        if (co,v)<(best[0],best[1] or ((99,99),)):best[:]=[co,v]
        return
    for o in opt[c]:
        if not m&o[3] and not r&o[4]:rec(c+1,m|o[3],r|o[4],co+o[0],v+((o[1],o[2]),))
rec(0,0,0,0,());print(best,list(map(len,opt)))
A1='|'.join(f"{C[c]['id']}:{J[i]['id']}>{J[j]['id']}" for c,(i,j) in enumerate(best[1]))+f'|{best[0]}'
R=b['rays'];X={}
def on(p,r):
    _,o,d=r;t=None
    for q,x,y in zip(p,o,d):
        if y==0:
            if q!=x:return False
        else:
            u=Fr(q-x)/y
            if u<0 or t is not None and u!=t:return False
            t=u
    return True
def cross(u,v):return(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
for r,s in itertools.combinations(R,2):
    w=[y-x for x,y in zip(r[1],s[1])];k=cross(r[2],s[2]);q=sum(z*z for z in k)
    if not q or sum(x*y for x,y in zip(w,k)):continue
    t=Fr(sum(x*y for x,y in zip(cross(w,s[2]),k)),q);p=tuple(x+t*d for x,d in zip(r[1],r[2]))
    if p not in X:X[p]=[z[0] for z in R if on(p,z)]
T=sorted(X.items(),key=lambda z:-len(z[1]));print([(list(map(str,p)),len(v)) for p,v in T[:3]])
p,v=T[0];go(25,[A1,','.join(map(str,p))+'|'+','.join(sorted(r[0] for r in R if r[0] not in v))])
