from drv import *
import base64,io,wave,numpy as np,random,zlib as Z
a,b=load(6);C=a['receiver-card.json']
def wav(n):
    w=wave.open(io.BytesIO(base64.b64decode(a[n]['base64'])));z=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float).reshape(-1,2);return z[:,0]-z[:,1]
P,x=wav('pilot.wav'),wav('receiver.wav')
nz=np.where(abs(P)>200)[0];g=np.where(np.diff(nz)>12)[0]
print(len(P),len(x),nz[0],nz[-1],[(nz[i],nz[i+1]) for i in g],abs(P).max())
s=[nz[0]]+[nz[i+1] for i in g];e=[nz[i] for i in g]+[nz[-1]]
du=[q-p+1 for p,q in zip(s,e)];print(du,[d/n for d,n in zip(du,C['nominal_pilot_samples'])])
f=round(sum(du))/1440
lo,hi=C['low_nominal_hz'],C['high_nominal_hz'];F=np.array(lo+hi)
al=C['alphabet'];N=61;res=set();best=[]
for f in sorted({round(sum(du)/1440*320+k)/320 for k in range(-4,5)}|{sum(du)/1440}):
    t=np.arange(len(x));cx=np.vstack([np.zeros(12),np.cumsum(x[:,None]*np.exp(-2j*np.pi*t[:,None]*F/f/8000),0)])
    A,B=round(640*f),round(800*f)
    for D in ([A,B],[B,A]):
        off=np.concatenate([[0],np.cumsum([D[i%2] for i in range(N)])]);st=np.arange(0,1001);st=st[st+off[-1]<=len(x)]
        if not len(st):continue
        sc=0
        for i,c in enumerate(C['sync']):
            k=al.index(c);q=abs(cx[st+off[i+1]]-cx[st+off[i]]);sc=sc+q[:,k//8]+q[:,4+k%8]
        j=sc.argmax();p=st[j]+off;q=abs(cx[p[1:]]-cx[p[:-1]])
        T=''.join(al[8*r[:4].argmax()+r[4:].argmax()] for r in q);v=0
        for c in T[54:]:v=v*32+al.index(c)
        ok=v==Z.crc32(T[6:54].encode());best.append((sc[j],f,D,st[j],T,ok))
best.sort(key=lambda z:-z[0])
for z in best[:4]:print(z)
A1=next(z[4][6:54] for z in best if z[5])
T=b['impulse-calibration.json']['trials'];R=b['shuffled-ring.json']
X=np.array([t[0]+[1] for t in T],float);y=np.array([t[1] for t in T],float);y1=y-X[:,0]
rng=np.random.default_rng(0)
while 1:
    i=rng.choice(len(T),9,replace=False)
    try:c=np.linalg.solve(X[i,1:],y1[i])
    except Exception:continue
    c=np.round(c)
    if (abs(X[:,1:]@c-y1)<.5).sum()>=32:break
c=[1]+[int(v) for v in c];print(c)
for r in range(len(R['samples'])):
    S=R['samples'][r:]+R['samples'][:r];h=R['history_oldest_first'][:]
    for v in S:h.append(v-c[9]-sum(c[i]*h[-i] for i in range(1,9)))
    m=h[8:]
    if all(0<=v<128 for v in m) and Z.crc32(bytes(m))==R['message_crc32']:break
else:raise SystemExit('no rot')
go(6,[A1,bytes(m).decode()+'|'+','.join(map(str,c))])
