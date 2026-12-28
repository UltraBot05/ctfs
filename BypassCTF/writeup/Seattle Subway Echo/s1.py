import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
a,b=load(1); j=obs(a); p=j['prime']; R=j['rows']
def pdiv(a,b):
    a=a[:];q=[0]*(len(a)-len(b)+1);iv=pow(b[-1],-1,p)
    for i in range(len(q)-1,-1,-1):
        q[i]=a[i+len(b)-1]*iv%p
        for k,v in enumerate(b): a[i+k]=(a[i+k]-q[i]*v)%p
    while a and not a[-1]: a.pop()
    return q,a
def gcd(a,b):
    while b: a,b=b,pdiv(a,b)[1]
    return a
M=[[pow(x,k,p) for k in range(18)]+[-y*pow(x,k,p)%p for k in range(16)]+[y*pow(x,16,p)%p] for x,y in R]
s,nl=solve_mod(M,p); print('null',nl); P,Q=s[:18],s[18:]+[1]
g=gcd(P,Q); N=pdiv(P,g)[0]; D=pdiv(Q,g)[0]; iv=pow(D[-1],-1,p); N=[v*iv%p for v in N]; D=[v*iv%p for v in D]
ev=lambda c,x:sum(v*pow(x,k,p) for k,v in enumerate(c))%p
bad=sorted(x for x,y in R if ev(N,x)!=y*ev(D,x)%p); print(len(N),len(D),len(bad)); assert len(bad)==12
A1='|'.join(','.join(map(str,v)) for v in (N,D,bad))
j=obs(b); pr=j['probes']; mp=[]
for o in range(32):
    best=sorted(((sum((x>>i&1)^(y>>o&1)^m for x,y in pr),i,m) for i in range(32) for m in (0,1)))[:2]; mp.append(best[0]); assert best[0][0]<best[1][0]-5
print(sum(q[0] for q in mp),len({q[1] for q in mp}))
A2=b''.join(sum(((y>>o&1)^m)<<i for o,(_,i,m) in enumerate(mp)).to_bytes(4,'little') for y in j['target']); print(A2)
finish(1,[A1,A2.rstrip(b'\0').decode()])
