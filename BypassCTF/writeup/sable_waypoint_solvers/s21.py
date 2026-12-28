from drv import *
import numpy as np,collections,itertools
from scipy.spatial import cKDTree
a,b=load(21);P=a['plate.json'];b=b['observations.json']
st=a['catalog.json']['stars'];Z={s[0]:complex(s[1],s[2]) for s in st};ids=[s[0] for s in st]
D=np.array([complex(*x) for x in P['detected_stars']]);F=np.array([complex(*x) for x in P['fiducials']]);cid=P['possible_fiducial_ids'];tol=P['matching_tolerance']
xy=lambda z:np.column_stack([z.real,z.imag]);allr=[];lo,hi=P['scale_bounds']
for refl in (0,1):
    z=np.array([Z[i] for i in ids]);cz=np.array([Z[i] for i in cid])
    if refl:z=z.conj();cz=cz.conj()
    for f0,f1 in ((0,1),(0,2),(1,3)):
      for i in range(len(cid)):
        for j in range(len(cid)):
            if i==j:continue
            s=(F[f1]-F[f0])/(cz[j]-cz[i])
            if not lo-.01<=abs(s)<=hi+.01:continue
            t=F[f0]-s*cz[i];q=s*cz+t;d=abs(F[:,None]-q[None]);m=d.argmin(1)
            if (d.min(1)<9).all() and len(set(m))==5:
                for _ in range(4):
                    # refine on fiducials + detections
                    T=cKDTree(xy(s*z+t));dd,k=T.query(xy(D));g=dd<6
                    X=np.r_[cz[m],z[k[g]]];Y=np.r_[F,D[g]];A=np.column_stack([X,np.ones(len(X))]);(s,t),*_=np.linalg.lstsq(A,Y,rcond=None)
                T=cKDTree(xy(s*z+t));dd,k=T.query(xy(D));g=dd<=tol
                fd=abs(F-(s*cz[m]+t));allr.append((int(g.sum()),refl,abs(s),fd.max(),tuple(sorted({ids[q] for q in k[g]})),tuple(sorted(cid[q] for q in m)),sorted(dd[dd<12].round(1))))
allr=sorted({r[:6]:r for r in allr}.values(),key=lambda r:-r[0])
for r in allr[:4]:print(r[:4],len(r[4]),r[5],r[6])
r=allr[0];A1=','.join(r[4])+'|'+','.join(r[5])
O=b['probes'];M=251;best=(0,)
N=sum(len(m)-1 for m,_ in O)
for p in range(5,11):
    for x in range(M):
        cs=[collections.Counter() for _ in range(p)]
        for m,c in O:
            for i in range(1,len(m)):cs[i%p][(c[i]-m[i]-x*c[i-1])%M]+=1
        n=sum(c.most_common(1)[0][1] for c in cs)
        if n>best[0]:best=(n,p,x,[c.most_common(1)[0][0] for c in cs])
n,p,x,k=best;print(N,best);k0=collections.Counter((c[0]-m[0])%M for m,c in O).most_common(1)[0][0]
T=b['target'];pt=[(T[0]-k0)%M]+[(T[i]-k[i%p]-x*T[i-1])%M for i in range(1,len(T))]
print(bytes(pt))
go(21,[A1,bytes(pt).decode()])
