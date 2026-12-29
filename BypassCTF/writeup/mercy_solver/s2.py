import sys,wave,json,numpy as np
w=wave.open(sys.argv[1]);w.setpos(3292800);x=np.frombuffer(w.readframes(240*8369),'<i2').reshape(240,8369,2).astype(int)
D=json.loads(open('stage1.bin','rb').read());sync=np.array(D['acquisition']['sync_iq'])
def wir(a,sw,s0,s1):
    a=a[...,::-1] if sw else a
    return a*np.array([s0,s1])
W=[(sw,a,b) for sw in(0,1) for a in(1,-1) for b in(1,-1)]
P={}
for i in range(240):
    h=[(l,v) for l in range(32) for v in W if (wir(x[i,l:l+11],*v)==sync).all()]
    assert len(h)==1,(i,h)
    l,v=h[0];q=wir(x[i,l:l+133+8192],*v)
    a1,a2=q[11],q[12]
    b,rm=divmod(a1[0]-1000,73);r,rm2=divmod(-700-a1[1],41)
    assert rm==0 and rm2==0 and a2[0]==-1200-13*r and a2[1]==400+31*b,(i,a1,a2)
    assert (int(b),int(r)) not in P;P[int(b),int(r)]=q
assert len(P)==240
C=lambda a:a[...,0]+1j*a[...,1]
banks=[];info=[]
for b in range(24):
    M=np.zeros((3,10,8),complex);bad=0
    for r in range(10):
        cal=C(P[b,r][13:133]).reshape(8,3,5)
        for s in range(8):
            med=np.median(cal[s].real,0)+1j*np.median(cal[s].imag,0)
            bad+=int((cal[s]!=med).sum());assert not med[3:].any()
            M[:,r,s]=med[:3]/2500
    Y=np.stack([C(P[b,r][133:]) for r in range(10)],1)
    raw=np.stack([P[b,r][133:] for r in range(10)],1)
    er=(np.abs(raw)>=32767).all(2)
    S=np.zeros((8194,8),complex);cache={};mr=0;mf=0
    for n in range(8192):
        live=tuple(np.where(~er[n])[0]);assert len(live)>=8
        if live not in cache:
            A=M[0][list(live)];assert np.linalg.matrix_rank(A)==8;cache[live]=(A,np.linalg.pinv(A))
        A,Ai=cache[live]
        y=(Y[n]-M[1]@S[n+1]-M[2]@S[n])[list(live)]
        s=Ai@y;sr=np.round(s.real)+1j*np.round(s.imag)
        mf=max(mf,abs(s-sr).max());mr=max(mr,abs(A@sr-y).max());S[n+2]=sr
    banks.append(S[2:]);info.append((bad,int(er.sum()),round(float(mf),4),float(mr),float(np.abs(S).max())))
    print(b,info[-1],flush=True)
np.save('S.npy',np.array(banks))
print(M[0][:3].tolist())
