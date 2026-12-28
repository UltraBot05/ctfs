from drv import *
import itertools
from fractions import Fraction as Fr
a,b=load(48);a=a["observations.json"];b=b["alignment.json"];M={}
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
oo=[]
for c,y in a['targets']:
    A,B,C=M[c];s=[x for x in range(100000) if A*x*x+B*x+C==y];assert len(s)==1;oo+=s
q=a;a=b
F,S=a['first'],a['second'];f,s=len(F),len(S);D=[[0]*(s+1) for _ in range(f+1)]
def op(i,j):
    r=[]
    if i<f:r.append((D[i+1][j]+a['deletion'][F[i]],'D'))
    if j<s:r.append((D[i][j+1]+a['insertion'][S[j]],'I'))
    if i<f and j<s:r.append((D[i+1][j+1]+a['substitution'][F[i]][S[j]],'M'))
    return min(r)
for i in range(f,-1,-1):
    for j in range(s,-1,-1):
        if (i,j)!=(f,s):D[i][j]=op(i,j)[0]
i=j=0;o=''
while (i,j)!=(f,s):
    k=op(i,j)[1];o+=k;i+=k!='I';j+=k!='D'
A1=f'{D[0][0]}|{o}'
go(48,[",".join(map(str,oo)),A1])
