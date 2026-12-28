from drv import *
import random,zlib as Z
a,b=load(8);a=a['observations.json'];p=257;O=a['probes']
def ap(M,x):
    A,B,C,D=M
    n,d=(A,C) if x==p else (A*x+B,C*x+D)
    n%=p;d%=p
    return p if d==0 else n*pow(d,-1,p)%p
def fit(P):
    # matrix from 3 points; y(Cx+D)=Ax+B ; y=inf: Cx+D=0
    R=[]
    for x,y in P:R.append([0,0,x,1] if y==p else ([-x,-1,x*y,y] if x!=p else [-1,0,y,0]))
    R=[[v%p for v in r] for r in R];piv=[];r=0
    for c in range(4):
        q=next((i for i in range(r,3) if R[i][c]),None)
        if q is None:continue
        R[r],R[q]=R[q],R[r];v=pow(R[r][c],-1,p);R[r]=[z*v%p for z in R[r]]
        for i in range(3):
            if i!=r:f=R[i][c];R[i]=[(z-f*w)%p for z,w in zip(R[i],R[r])]
        piv.append(c);r+=1
        if r==3:break
    if r<3:return
    f=({0,1,2,3}-set(piv)).pop();s=[0]*4;s[f]=1
    for i,c in enumerate(piv):s[c]=-R[i][f]%p
    return s
while 1:
    M=fit(random.sample(O,3))
    if M and (M[0]*M[3]-M[1]*M[2])%p and sum(ap(M,x)==y for x,y in O)>=len(O)-9:break
A,B,C,D=M;I=(D,-B,-C,A)
for m in (I,M):
    v=[ap(m,t) for t in a['target']]
    if all(x<128 for x in v) and hashlib.sha256(bytes(v)).hexdigest()==a['answer_sha256']:A1=bytes(v).decode()
print(A1)
T=b['known-experiments.json']['training'];ms=[];po=[]
for ch in range(3):
    best=[]
    for m in range(1,32):
        e=n=0
        for t in T:
            h=0
            for i,q in enumerate(t['input']):
                x=(h<<1)|int(q);h=x&15
                e+=(x&m).bit_count()%2^int(t['output'][3*i+ch]);n+=1
        best+=[(e,m,0),(n-e,m,1)]
    best.sort();print(best[:2]);ms.append(best[0][1]);po.append(best[0][2])
E=b['capture.json']['encoded'];E=E if isinstance(E,str) else E
n=len(E)//3
def out(x):return [(x&m).bit_count()%2^q for m,q in zip(ms,po)]
OX=[out(x) for x in range(32)]
S={0:(0,None)}
tb=[]
for i in range(n):
    y=[int(c) for c in E[3*i:3*i+3]];N={};
    for h,(c,_) in S.items():
        for q in (0,1) if i<n-4 else (0,):
            x=(h<<1)|q;d=c+sum(u!=v for u,v in zip(OX[x],y));k=x&15
            if k not in N or d<N[k][0]:N[k]=(d,(h,q))
    tb.append(N);S=N
h=0;bits=[]
for N in tb[::-1]:h,q=N[h][1];bits.append(q)
bits=bits[::-1][:n-4];by=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,len(bits),8))
print(S[0][0],by,Z.crc32(by[:-4])==int.from_bytes(by[-4:],'big'))
go(8,[A1,by[:-4].decode()+'|'+','.join(map(str,ms))+'|'+''.join(map(str,po))])
