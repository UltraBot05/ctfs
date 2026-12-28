from drv import *
from fractions import Fraction as F
d=json.load(open('p27.json'))['data'];W=d['transition_weights'];n=8
M=[[F(i==j)-F(W[i][j],sum(W[i])) for j in range(n)]+[F(d['step_cost'][i])] for i in range(n)]
for i in range(n):
    p=next(r for r in range(i,n) if M[r][i]);M[i],M[p]=M[p],M[i]
    M[i]=[x/M[i][i] for x in M[i]]
    for r in range(n):
        if r!=i:f=M[r][i];M[r]=[a-f*b for a,b in zip(M[r],M[i])]
step(28,[[r[n].numerator,r[n].denominator] for r in M])
