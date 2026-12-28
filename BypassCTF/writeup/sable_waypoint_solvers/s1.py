from drv import *
from z3 import *
import random
a,b=[list(x.values())[0] for x in load(1)]
X=[Int(f'x{i}') for i in range(64)];s=Solver()
for x in X:s.add(x>=1,x<=8)
for i in range(8):s.add(Distinct(X[8*i:8*i+8]),Distinct(X[i::8]))
for c in a['cages']:s.add(Sum([X[i] for i in c['cells']])==c['sum'])
for i,v in a['givens']:s.add(X[i]==v)
assert s.check()==sat
m=s.model();g=[m[x].as_long() for x in X]
s.add(Or([x!=v for x,v in zip(X,g)]));print('unique',s.check()==unsat)
p=b['p'];O=b['observations']
def solve(A):
    n=len(A)
    for i in range(n):
        q=next((r for r in range(i,n) if A[r][i]),None)
        if q is None:return
        A[i],A[q]=A[q],A[i];v=pow(A[i][i],-1,p);A[i]=[x*v%p for x in A[i]]
        for r in range(n):
            if r!=i and A[r][i]:f=A[r][i];A[r]=[(x-f*y)%p for x,y in zip(A[r],A[i])]
    return [r[-1] for r in A]
while 1:
    c=solve([[pow(x,k,p) for k in range(9)]+[(y-pow(x,9,p))%p] for x,y in random.sample(O,9)])
    if not c:continue
    f=lambda x:(sum(v*pow(x,k,p) for k,v in enumerate(c))+pow(x,9,p))%p
    if sum(f(x)==y for x,y in O)>=22:break
go(1,[''.join(map(str,g)),','.join(str(x) for x in range(p) if f(x)==0)])
