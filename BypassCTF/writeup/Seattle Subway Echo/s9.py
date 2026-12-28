import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
a,b=load(9); j=obs(a); pr=j['probes']; mp=[]
for o in range(8): mp.append(min((sum((x>>i&1)^(y>>o&1)^m for x,y in pr),i,m) for i in range(8) for m in (0,1)))
print(mp); nb=[]
for y in j['channel']:
    x=sum(((y>>o&1)^m)<<i for o,(_,i,m) in enumerate(mp)); B=[0]+[x>>i&1 for i in range(7)]; s=0
    for i in range(1,8): s^=i*B[i]
    if s: B[s]^=1
    nb.append(B[3]<<3|B[5]<<2|B[6]<<1|B[7])
A1=bytes(u<<4|v for u,v in zip(nb[::2],nb[1::2])); print(A1)
j=obs(b);p=j['p'];n=17; cv=lambda k,x:[sum(k[i]*x[(t-i)%n] for i in range(n))%p for t in range(n)]; best=(-1,)
for x,y in j['probes']:
    k,nl=solve_mod([[x[(t-i)%n] for i in range(n)]+[y[t]] for t in range(n)],p)
    if nl==0: best=max(best,(sum(cv(k,u)==v for u,v in j['probes']),k))
print(best); k=best[1]; o=[]
for y in j['target']: o+=solve_mod([[k[(t-i)%n] for i in range(n)]+[y[t]] for t in range(n)],p)[0]
print(o); A2=bytes(o).rstrip(b'\0'); finish(9,[A1.decode(),A2.decode()])
