import json,hashlib,itertools,collections
j=json.load(open('p4/1_job-shop.json'))['jobs'];J=len(j)
best=[10**9,None]
def go(nx,jr,mr,seq):
    lb=max(max(jr[i]+sum(d for _,d in j[i][nx[i]:]) for i in range(J)),
           max(mr[m]+sum(d for i in range(J) for mm,d in j[i][nx[i]:] if mm==m) for m in range(3)))
    if lb>=best[0]: return
    if len(seq)==15: best[:]=[lb,seq];return
    for i in range(J):
        if nx[i]<3:
            m,d=j[i][nx[i]];e=max(jr[i],mr[m])+d
            go(nx[:i]+[nx[i]+1]+nx[i+1:],jr[:i]+[e]+jr[i+1:],mr[:m]+[e]+mr[m+1:],seq+[i])
go([0]*J,[0]*J,[0]*3,[])
a=f"{best[0]}|{','.join(map(str,best[1]))}";print(a);json.dump(a,open('a7.json','w'))
o=json.load(open('p4/2_observations.json'))
ch=collections.defaultdict(list)
for c,t,l in o['tie_points']: ch[c].append((t,l))
from fractions import Fraction as F
fit={}
for c,p in ch.items():
    top=(0,)
    for (x1,y1),(x2,y2),(x3,y3) in itertools.combinations(p,3):
        if len({x1,x2,x3})<3: continue
        d1=F(y2-y1,x2-x1);d2=F(y3-y1,x3-x1);A=(d2-d1)/(x3-x2);B=d1-A*(x1+x2);C=y1-A*x1*x1-B*x1
        if A<=0 or any(v.denominator>1 for v in (A,B,C)): continue
        A,B,C=int(A),int(B),int(C)
        n=sum(A*x*x+B*x+C==y for x,y in p)
        if n>top[0]: top=(n,A,B,C)
        if n>len(p)*0.6: break
    fit[c]=top
res=[]
for c,l in o['targets']:
    n,A,B,C=fit[c]
    s=[t for t in range(100000) if A*t*t+B*t+C==l];assert len(s)==1,(c,s);res.append(s[0])
a=','.join(map(str,res));print(a,hashlib.sha256(a.encode()).hexdigest()==o['answer_sha256']);json.dump(a,open('a8.json','w'))
