import sys,wave,zlib,numpy as np
w=wave.open(sys.argv[1]);x=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2).astype(float)
z=x[:,0]+1j*x[:,1]
S=z[:980*35*96].reshape(980*35,96)
n=np.arange(96);T=[]
for s in range(257):
    a,b=divmod(s,17)
    # discrete phase increments f(n)
    ph=np.concatenate([[0],np.cumsum(2*np.pi*(700+320*a+250*b*n[:-1]/96)/24000)])
    T.append(np.exp(1j*ph))
T=np.array(T)
P=np.abs(S@T.conj().T).reshape(980,35,257);M=np.abs(S.conj()@T.conj().T).reshape(980,35,257)
p=257
def solve(A,b):
    A=[r+[v] for r,v in zip(A,b)];R=len(A);C=len(A[0])-1;piv=[];r=0
    for c in range(C):
        k=next((i for i in range(r,R) if A[i][c]),None)
        if k is None: continue
        A[r],A[k]=A[k],A[r];iv=pow(A[r][c],-1,p);A[r]=[v*iv%p for v in A[r]]
        for i in range(R):
            if i!=r and A[i][c]:
                f=A[i][c];A[i]=[(u-f*v)%p for u,v in zip(A[i],A[r])]
        piv.append(c);r+=1
    if any(A[i][C] for i in range(r,R)): return None
    s=[0]*C
    for i,c in enumerate(piv): s[c]=A[i][C]
    return s
def bw(y):
    for e in range(0,5):
        A=[];b=[]
        for x_,v in enumerate(y,1):
            A.append([pow(x_,j,p) for j in range(24+e)]+[-v*pow(x_,j,p)%p for j in range(e)]);b.append(v*pow(x_,e,p)%p)
        s=solve(A,b)
        if s is None: continue
        Q=s[:24+e];E=s[24+e:]+[1];q=[0]*24;r=Q[:]
        for i in range(len(Q)-len(E),-1,-1):
            c=r[i+e];q[i]=c
            for j,ev in enumerate(E): r[i+j]=(r[i+j]-c*ev)%p
        if not any(r): return q,sum(sum(q[j]*pow(x_,j,p) for j in range(24))%p!=v for x_,v in enumerate(y,1))
pages={};errs=[];flip=0
for k in range(980):
    a=P[k].argmax(1);m=M[k].argmax(1)
    inv=M[k].max(1).sum()>P[k].max(1).sum()
    s=(m if inv else a).tolist();flip+=int(inv)
    assert s[0]==256,(k,s[:3])
    q,ne=bw(s[3:]);errs.append(ne);idx=s[1]+257*s[2];assert idx not in pages;pages[idx]=q
assert sorted(pages)==list(range(980))
b=[v for i in range(980) for v in pages[i]]
assert max(b[:23514])<256
o=zlib.decompress(bytes(b[:23514]))
open('stage1.bin','wb').write(o)
print('flipped',flip,'maxerr',max(errs),'total',sum(errs),len(o));print(o[:4000])
