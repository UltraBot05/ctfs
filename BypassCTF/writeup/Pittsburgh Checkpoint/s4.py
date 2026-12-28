import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
a,b=load(4); j=obs(b); p=251; best=(-1,)
for per in range(5,11):
    for A in range(1,p):
        cs=[collections.Counter() for _ in range(per)]
        for m,c in j['probes']:
            for i in range(1,len(m)): cs[i%per][(c[i]-m[i]-A*c[i-1])%p]+=1
        q=[x.most_common(1)[0] for x in cs]; best=max(best,(sum(n for _,n in q),-per,A,[v for v,_ in q]))
n,per,A,k=best; per=-per; print(best,sum(len(m)-1 for m,_ in j['probes']))
iv=collections.Counter((c[0]-m[0]-k[0])*pow(A,-1,p)%p for m,c in j['probes']).most_common(2); print(iv); q=iv[0][0]; o=[]
for i,c in enumerate(j['target']): o.append((c-k[i%per]-A*q)%p); q=c
finish(4,[sheared(a),bytes(o).rstrip(b'\0').decode()])
