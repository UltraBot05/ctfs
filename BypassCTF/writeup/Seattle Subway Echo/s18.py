import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
import base64,zlib,io,wave,numpy as np
a,b=load(18); j=obs(a); al=j['alphabet']; n=j['original_length']
def ed(a,b):
    p=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        q=[i]
        for k,y in enumerate(b,1): q.append(min(p[k]+1,q[-1]+1,p[k-1]+(x!=y)))
        p=q
    return p[-1]
res={}
for r in j['records']:
    cp=r['copies']; f=lambda s:sum(ed(s,c) for c in cp)
    for st in cp:
        s=st; v=f(s)
        while 1:
            N={s[:i]+c+s[i+1:] for i in range(len(s)) for c in al}|{s[:i]+s[i+1:] for i in range(len(s))}|{s[:i]+c+s[i:] for i in range(len(s)+1) for c in al}
            hit=next((t for t in N|{s} if len(t)==n and zlib.crc32(t.encode())==r['crc32'] and max(ed(t,c) for c in cp)<=2),None)
            if hit: break
            m=min(N,key=f)
            if f(m)>=v: break
            s,v=m,f(m)
        if hit: res[r['index']]=hit; break
    print(r['index'],res.get(r['index']))
A1=''.join(res[i] for i in range(len(j['records'])))
O={o['name']:o for o in b['observations']}; C=O['terminal-card.json']['json']
def rd(k):
    w=wave.open(io.BytesIO(base64.b64decode(O[k]['base64']))); print(k,w.getparams()); return np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float),w.getframerate()
T,fs=rd('training.wav'); X,_=rd('recording.wav'); ts=C['training_symbols']; L=len(T)//len(ts); fac=L/C['nominal_training_samples']; F=np.array(C['nominal_frequency_candidates']); print(L,fac)
def dem(x): return np.vstack([np.zeros(len(F)),np.cumsum(x[:,None]*np.exp(-2j*np.pi*np.outer(np.arange(len(x)),F/fac/fs)),0)])
cs=dem(T); mp={}
for i,c in enumerate(ts):
    e=abs(cs[(i+1)*L]-cs[i*L]); o=np.argsort(-e); mp[c]=tuple(sorted(o[:2].tolist())); assert e[o[1]]>1.5*e[o[2]],(c,e[o[:4]])
assert len(set(mp.values()))==32; inv={v:k for k,v in mp.items()}
cs=dem(X); ns=len(C['sync'])+C['payload_symbols']+7; pi=np.array([mp[c] for c in al]); best=[]
def read(s,ln):
    p=s+np.r_[0,np.cumsum(ln)]
    if p[-1]>len(X): return None
    E=abs(cs[p[1:]]-cs[p[:-1]])/np.array(ln)[:,None]; sc=E[:,pi[:,0]]+E[:,pi[:,1]]; return sc.max(1).mean(),''.join(al[i] for i in sc.argmax(1))
for d in C['actual_duration_delta_candidates']:
    for u in ((L,L+d),(L+d,L),(L-d,L),(L,L-d),(L-d//2,L+d-d//2),(L+d-d//2,L-d//2)):
        ln=[u[i%2] for i in range(ns)]
        for s in range(C['start_interval'][0],C['start_interval'][1]+1,3):
            r=read(s,ln)
            if r: best.append((r[0],s,d,u,r[1]))
best.sort(reverse=True)
for q in best[:5]: print(q)
def ok(t):
    v=0
    for c in t[70:]: v=v*32+al.index(c)
    return t[:6]==C['sync'] and v==zlib.crc32(t[6:70].encode())
A2=next((q[4] for q in best if ok(q[4])),None); print(A2)
A2=A2[6:70]+'|'+','.join(f'{F[mp[c][0]]}/{F[mp[c][1]]}' for c in al)
finish(18,[A1,A2])
