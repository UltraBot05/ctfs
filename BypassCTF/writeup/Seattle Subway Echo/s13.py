import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
import base64,zlib,numpy as np
a,b=load(13); j=obs(a); n=7; inp=[None]*n; M={}
for o in range(n):
    c=[]
    for i in range(n):
        m={};ok=1
        for x,y in j['probes']:
            for k in range(0,len(x),n): ok&=m.setdefault(y[k+o],x[k+i])==x[k+i]
        if ok and len(set(m.values()))==len(m): c.append(i); M.update(m)
    assert len(c)==1,c; inp[o]=c[0]
t=j['target']; r=['']*len(t)
for k in range(0,len(t),n):
    for o in range(n): r[k+inp[o]]=M[t[k+o]]
A1=''.join(r)[:j['length']]; print(A1,''.join(r))
f={o['name']:o for o in b['observations']}; g=lambda k:np.frombuffer(base64.b64decode(f[k]['base64']),'<i2').astype(float)
C=f['receiver.json']['json']; cap=g('capture.i16'); pi=g('pilot.i16'); ed=np.flatnonzero(np.diff(np.r_[0,np.sign(pi),0])); runs=np.diff(ed); base=runs.min(); ex=np.flatnonzero(runs>base)+1
print(len(cap),base,ex.tolist()); p=ex[0]; assert all(e==p*(q+1) for q,e in enumerate(ex))
nb=16+C['payload_bytes']*14; ch=np.arange(nb*31+1); pos=ch*base+ch//p
sync=np.array([1 if c=='1' else -1 for c in C['sync']]); lo,hi=C['start_interval']
def search(x):
    cs=np.r_[0,np.cumsum(x)]; R=[]
    for s in range(lo,hi+1):
        if s+pos[-1]>len(x): break
        c=np.diff(cs[s+pos]).reshape(nb,31)
        for k,code in enumerate(C['chip_candidates']):
            y=c@np.array(code); R.append((abs(y[:16]@sync)/16,abs(y).mean(),s,k,y))
    return sorted(R,key=lambda v:-v[1])
R=search(cap); print([(round(u,1),round(v,1),s,k) for u,v,s,k,_ in R[:12]]); print('by sync',[(round(u,1),round(v,1),s,k) for u,v,s,k,_ in sorted(R,key=lambda v:-v[0])[:8]])
def dem(y):
    y=y*np.sign(y[:16]@sync); print('sync errs',(np.sign(y[:16])!=sync).sum(),'min/mean',abs(y).min()/abs(y).mean()); w=(y[16:]>0).astype(int).reshape(7,-1).T; o=[]
    for q in w:
        s=0
        for i in range(7): s^=(i+1)*int(q[i])
        q=q.copy()
        if s: q[s-1]^=1
        o.append(q[2]<<3|q[4]<<2|q[5]<<1|q[6])
    d=bytes(int(u)<<4|int(v) for u,v in zip(o[::2],o[1::2])); return d,zlib.crc32(d[:-4])==int.from_bytes(d[-4:],'big')
A2=None; seen=set()
for u,v,s,k,y in R[:12]+sorted(R,key=lambda v:-v[0])[:8]:
    if (s,k) in seen: continue
    seen.add((s,k)); d,ok=dem(y); print(s,k,d,ok)
    if ok: A2=d[:-4].decode()
finish(13,[A1,A2])
