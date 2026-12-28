from drv import *
from modp import solve
import random
a,b=[x['observations.json'] for x in load(26)];p=a['p'];P=[]
for u,v,y in a['shares']:
    c=[x for x in range(1,101) if (x*x+17*x+9)%p==u and (x**3+3*x)%p==v]
    if len(c)==1:P.append((c[0],y))
print(len(P));random.seed(1)
while 1:
    c=solve([[pow(x,k,p) for k in range(12)]+[y] for x,y in random.sample(P,12)],p)
    if c and sum(sum(q*pow(x,k,p) for k,q in enumerate(c))%p==y for x,y in P)>=len(P)-9:break
A1=','.join(map(str,c));p=257
(x,y),(z,w)=b['probes'][:2];A=(y[0]-w[0])*pow(x[0]-z[0],-1,p)%p;u=(y[0]-A*x[0])%p
S0=(y[1]-A*x[1]-u-5*x[0]-y[0])*pow(2,-1,p)%p;B=(u-S0)%p
def ok(m,c):
    S=S0
    for x,y in zip(m,c):
        if (A*x+B+S-y)%p:return False
        S=(3*S+5*x+y)%p
    return True
print(A,B,S0,[ok(*q) for q in b['probes']])
S=S0;o=[]
for y in b['target']:x=(y-B-S)*pow(A,-1,p)%p;o.append(x);S=(3*S+5*x+y)%p
print(o);go(26,[A1,bytes(o).decode()])
