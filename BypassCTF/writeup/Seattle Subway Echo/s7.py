import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
import base64,collections,numpy as np
a,b=load(7); C=obs(a); cal=[(bytes.fromhex(u),bytes.fromhex(v)) for u,v in C['calibration']]
L=[base64.b64decode(o['base64']) for o in a['observations'][1:]]; W=[bytearray(8) for _ in L[0]]; used=set()
for o in range(8):
    (n,i,m)=max((c[1],i,c[0]) for i in range(8) for c in collections.Counter(v[o]^u[i] for u,v in cal).most_common(1)); used.add(i); assert n>=len(cal)-4
    for w,x in zip(W,L[o]): w[i]=x^m
d=b''.join(W)[:C['size']]; print(len(used),hashlib.sha256(d).hexdigest()==C['archive_sha256']); A1=d[256:304].decode()
j=obs(b); imp=j['impulses']; rd=[(r['tick'],r['sensor']) for r in j['readings']]; sols=[]
X0,V0=[g.ravel() for g in np.meshgrid(np.arange(-150,151),np.arange(-50,51),indexing='ij')]
for dv in range(j['divisors'][0],j['divisors'][1]+1):
    x=X0.copy();v=V0.copy();H=[]
    for q in imp: v=v+q-x//dv; x=x+v; H.append(x)
    H=np.array(H); ok=np.flatnonzero((x==j['final_position'])&(abs(v)<=460))
    for z in ok:
        h=H[:,z]
        for k in range(-3,4):
            for g in j['gain_options']:
                r=[(t,s-g*int(h[t+k])) for t,s in rd if 0<=t+k<len(imp)]
                bi,n=collections.Counter(q for _,q in r).most_common(1)[0]
                if n>=len(rd)-6-2 and abs(bi)<=600: sols.append((n,int(X0[z]),int(V0[z]),dv,int(v[z]),k,g,bi,sorted(t for t,q in r if q!=bi)))
sols.sort(reverse=True); print(len(rd),len(imp),min(rd),max(rd)); print(sols[:6]); s=sols[0]
finish(7,[A1,','.join(map(str,s[1:8]))+'|'+','.join(map(str,s[8]))])
