from drv import *
from modp import solve
from fractions import Fraction as Fr
import collections,random
sys.setrecursionlimit(5000)
a,b=load(16);R=a['short-reads.json'];B=a['paired-reads.json']['bridges'];b=b['observations.json']
rc=lambda s:s.translate(str.maketrans('ACGT','TGCA'))[::-1];can=lambda s:min(s,rc(s))
c=collections.Counter(map(can,R['reads']));dep=R['nominal_depth'];M={k:int(v/dep+.5) for k,v in c.items()};M={k:v for k,v in M.items() if v}
L=R['length'];print(sum(M.values()),L,collections.Counter(M.values()),collections.Counter(c.values()));K=R['k'];sols=[];st=[0]
def okb(s):
    d=s+s[:200];
    for x in B:
        f=0
        for l,r in((x['left'],x['right']),(rc(x['right']),rc(x['left']))):
            i=d.find(l)
            while i>=0 and not f:
                f=d.startswith(r,i+x['start_distance']);i=d.find(l,i+1)
        if not f:return False
    return True
S=R['anchor'];M[can(S)]-=1
# iterative DFS
def nxt(s):return [z for z in 'ACGT' if M.get(can(s[-K+1:]+z),0)>0]
seq=list(S);stack=[nxt(S)];n=0;ecount=0
while stack:
    n+=1
    if n>3e7:print('limit');break
    if len(seq)==L+K-1:
        t=''.join(seq)
        if t[L:]==t[:K-1]:
            ecount+=1
            if okb(t[:L]):sols.append(t[:L])
        opts=[]; stack[-1]=[]
    if stack[-1]:
        z=stack[-1].pop();k=can(''.join(seq[-K+1:])+z)
        seq.append(z);M[k]-=1;stack.append(nxt(''.join(seq[-K:])))
    else:
        stack.pop()
        if stack:M[can(''.join(seq[-K:]))]+=1;seq.pop()
print('steps',n,'circuits',ecount,'sols',len(set(sols)))
p=(1<<61)-1;C=[(x,y,Fr(u),Fr(v)) for x,y,u,v in b['control']];m=lambda f:f.numerator*pow(f.denominator,-1,p)%p
C=[(x,y,m(u),m(v)) for x,y,u,v in C];U,V=map(m,map(Fr,b['photograph']));cand=set()
def ap(h,x,y):
    d=pow(h[6]*x+h[7]*y+101,-1,p);return (h[0]*x+h[1]*y+h[2])*d%p,(h[3]*x+h[4]*y+h[5])*d%p
for _ in range(3000):
    A=[]
    for x,y,u,v in random.sample(C,4):A+=[[x,y,1,0,0,0,-u*x,-u*y,101*u],[0,0,0,x,y,1,-v*x,-v*y,101*v]]
    h=solve([[q%p for q in r] for r in A],p)
    if h and sum(ap(h,x,y)==(u,v) for x,y,u,v in C)>=len(C)-5:break
for x in range(1,12):
    for y in range(1,12):
        if ap(h,x,y)==(U,V):cand.add(f'{x},{y}')
print(cand)
if len(set(sols))==1:go(16,[sols[0],cand.pop()])
