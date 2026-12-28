from drv import *
from modp import solve
import random,itertools
a,b=[x['observations.json'] for x in load(43)];N=1;X=[0]*5
for t in a['tables']:
    p=t['p'];R=t['rows'];s=None
    for c in itertools.combinations(R,5):
        z=solve([r[:] for r in c],p)
        if z and sum((sum(u*v for u,v in zip(z,r))-r[5])%p==0 for r in R)>=len(R)-3:s=z;break
    X=[(x+N*((v-x)*pow(N,-1,p)%p)) for x,v in zip(X,s)];N*=p
A1=','.join(map(str,X))
L=b['locations'];C=[[l for l,v in L if sum(x!=y for x,y in zip(v,w))==11] for _,w in b['aliases']];print(list(map(len,C)))
S=[]
def rec(d):
    if len(d)==len(C):
        s=','.join(d[i] for i in range(len(C)))
        if hashlib.sha256(s.encode()).hexdigest()==b['answer_sha256']:S.append(s)
        return
    i=min((i for i in range(len(C)) if i not in d),key=lambda i:sum(l not in d.values() for l in C[i]))
    for l in C[i]:
        if l not in d.values():rec({**d,i:l})
rec({});print(len(S));go(43,[A1,S[0]])
