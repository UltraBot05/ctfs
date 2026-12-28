from drv import *
import itertools,collections
from fractions import Fraction as Fr
a,b=load(19);a=a['observations.json'];b=b['observations.json'];p=a['p'];I={}
for L in 'ABCDEFG':
    P=[(x,y) for l,x,y in a['probes'] if l==L];c=collections.Counter()
    for (x,y),(u,v) in itertools.combinations(P,2):
        k=(y-v)*pow(x-u,-1,p)%p;c[k,(y-k*x)%p]+=1
    print(L,len(P),c.most_common(2));I[L]=[k for k,_ in c.most_common(3)]
r=[]
for cand in ([{l:I[l][0] for l in I}]):
    v=a['terminal']
    for l in reversed(a['program']):k,m=cand[l];v=(v-m)*pow(k,-1,p)%p
    print(v,hashlib.sha256(str(v).encode()).hexdigest()==a['answer_sha256']);A1=str(v)
bad=[];A={}
for f in range(4):
    C=[c for c in b['calibration'] if c[1]==f];S={}
    for t in itertools.combinations(C,3):
        (x0,y0),(x1,y1),(x2,y2)=[c[2:4] for c in t];d=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if not d:continue
        M=[]
        for g in (4,5):
            z0,z1,z2=[c[g] for c in t];u=(z1-z0)*(y2-y0)-(z2-z0)*(y1-y0);w=(x1-x0)*(z2-z0)-(x2-x0)*(z1-z0)
            if u%d or w%d:break
            u//=d;w//=d;M+=[u,w,z0-u*x0-w*y0]
        else:
            M=tuple(M)
            if M in S:continue
            S[M]=[c for c in C if (M[0]*c[2]+M[1]*c[3]+M[2],M[3]*c[2]+M[4]*c[3]+M[5])==(c[4],c[5])]
    M=max(S,key=lambda m:len(S[m]));print(f,len(C),len(S[M]),M);A[f]=M;bad+=[c[0] for c in C if c not in S[M]]
R=[]
for i,f,x,y,d in b['ranges']:M=A[f];R.append((i,M[0]*x+M[1]*y+M[2],M[3]*x+M[4]*y+M[5],d))
cnt={}
for t in itertools.combinations(R,3):
    (_,x0,y0,d0),(_,x1,y1,d1),(_,x2,y2,d2)=t
    a1,b1,c1=2*(x1-x0),2*(y1-y0),x1*x1+y1*y1-d1-x0*x0-y0*y0+d0
    a2,b2,c2=2*(x2-x0),2*(y2-y0),x2*x2+y2*y2-d2-x0*x0-y0*y0+d0
    D=a1*b2-a2*b1
    if not D:continue
    u=c1*b2-c2*b1;v=a1*c2-a2*c1
    if u%D or v%D:continue
    q=(u//D,v//D)
    if q in cnt:continue
    cnt[q]=[r for r in R if (r[1]-q[0])**2+(r[2]-q[1])**2==r[3]]
o=sorted(cnt,key=lambda q:-len(cnt[q]));print([(q,len(cnt[q])) for q in o[:4]]);q=o[0];g={r[0] for r in cnt[q]}
go(19,[A1,f'{q[0]},{q[1]}|'+','.join(sorted(bad))+'|'+','.join(sorted(r[0] for r in R if r[0] not in g))])
