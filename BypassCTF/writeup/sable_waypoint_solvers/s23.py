from drv import *
import itertools
from fractions import Fraction as Fr
a,b=load(23);a=a['observations.json'];b=b['automaton.json'];M={}
for ch in {c for c,_,_ in a['tie_points']}:
    P=[(x,y) for c,x,y in a['tie_points'] if c==ch];best=(0,)
    for t in itertools.combinations(P,3):
        (x0,y0),(x1,y1),(x2,y2)=t
        if len({x0,x1,x2})<3:continue
        d1,d2=Fr(y1-y0,x1-x0),Fr(y2-y0,x2-x0);A=(d2-d1)/(x2-x1)
        if A.denominator>1 or A<=0:continue
        B=d1-A*(x0+x1);
        if B.denominator>1:continue
        C=y0-A*x0*x0-B*x0;n=sum(A*x*x+B*x+C==y for x,y in P)
        if n>best[0]:best=(n,int(A),int(B),int(C))
    print(ch,len(P),best);M[ch]=best[1:]
o=[]
for c,y in a['targets']:
    A,B,C=M[c];s=[x for x in range(100000) if A*x*x+B*x+C==y];assert len(s)==1;o+=s
T,E,O=b['transition_cost'],b['emission_cost'],b['observations'];n=len(T);S=range(n)
F=[None]*len(O);F[-1]=[E[j][O[-1]] if j==b['terminal'] else 10**9 for j in S]
for t in range(len(O)-2,-1,-1):F[t]=[E[j][O[t]]+min(T[j][k]+F[t+1][k] for k in S) for j in S]
p=b['start'];c=min(T[p][k]+F[0][k] for k in S);path=''
for t in range(len(O)):p=min(S,key=lambda k:(T[p][k]+F[t][k],k));path+=b['states'][p]
go(23,[','.join(map(str,o)),f'{c}|{path}'])
