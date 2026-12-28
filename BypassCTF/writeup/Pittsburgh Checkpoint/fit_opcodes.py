# optional: python -I fit_opcodes.py   (after s0.py) shows where OPN in chain.py comes from
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import chain; chain.OPN=range(7)
from chain import *
import itertools
t=C[b'TRCE'];p=0;T=[]
while p<len(t): n=t[p]; T.append((t[p+1:p+81],ins(t[p+81:p+81+3*n]),t[p+81+3*n:p+161+3*n])); p+=161+3*n
PM=[max((collections.Counter(b[i]^e[o] for b,_,e in T).most_common(1)[0][::-1],i) for i in range(80)) for o in range(80)]
r=[]
for q in itertools.permutations(range(7)):
    v=0
    for b,I,e in T:
        s=list(b)
        for o,x,y in I: ex(s,q[o],x,y)
        v+=sum(s[i]^m!=e[o] for o,((_,m),i) in enumerate(PM))
    r.append((v,q))
r.sort(); print('wrong cells, numbering:',r[:3])
