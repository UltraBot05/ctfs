import sys
from sympy import Matrix
D='../extracted/raitctf-ten-pennants/01-the-night-log/'
rd=lambda f: open(D+f,encoding='utf-8').read()[:-1]
A=rd('alphabet.txt'); P=rd('known-opening.txt'); C=rd('log.txt')
print(len(A),len(P),len(C))
m=67
p=[A.index(c) for c in P]; c=[A.index(x) for x in C]
blk=lambda v:[v[i:i+4] for i in range(0,len(v)-len(v)%4,4)]
pb,cb=blk(p),blk(c)
import itertools
for combo in itertools.combinations(range(len(pb)),4):
    PM=Matrix([pb[i] for i in combo]).T; CM=Matrix([cb[i] for i in combo]).T
    if PM.det()%m==0: continue
    K=(CM*PM.inv_mod(m))%m
    Ki=K.inv_mod(m)
    out=''.join(A[int(x)] for b in cb for x in (Ki*Matrix(b))%m)
    print(repr(out)); break
