import json,numpy as np,itertools,hashlib,hmac
D=json.loads(open('stage1.bin','rb').read());S=np.load('S.npy');L=[1,16,256,4096];N=8192
x=np.arange(N-1)/N
F=[]
for b in range(24):
    mode='Q' if b<8 else 'C' if b<16 else 'R';d=2 if b<8 else 3
    res=[]
    for clock in range(-3,4):
        u=x+clock*x*(1-x)/16
        for rq in ([0] if b<16 else [1,2,3]):
            cs=[];err=0;mx=0
            for s in range(8):
                z=S[b,:,s];ok=(z[1:]!=0)&(z[:-1]!=0)
                dp=np.angle(z[1:]*z[:-1].conj());dp[dp<-np.pi/2]+=2*np.pi
                f=dp*24000/(2*np.pi);den=1+rq*u/4;w=np.abs(z[:-1])
                A=np.stack([u**k*L[k]/den for k in range(d+1)],1)
                c=np.linalg.lstsq(A[ok]*w[ok,None],(f*w)[ok],rcond=None)[0]
                # weighted error after snapping to the lattice
                ci=np.round(c).astype(int);e=((A@ci-f)*w)[ok];err+=(e**2).mean();cs.append([int(ci[k])*L[k] for k in range(d+1)])
                mx=max(mx,abs(c-ci).max())
            res.append((err,clock,rq,cs,mx))
    res.sort(key=lambda t:t[0])
    err,clock,rq,cs,mx=res[0]
    print(b,mode,clock,rq,round(err),'next',round(res[1][0]),'maxfrac',round(float(mx),2))
    F.append((mode,rq,cs))
json.dump(F,open('F.json','w'))
