import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
import zlib,itertools,numpy as np
a,b=load(4); j=obs(a); N=j['block_samples']; k=j['bin']
def dib(x):
    x=np.array(x,float).reshape(-1,N); z=np.fft.fft(x,axis=1)[:,k]; q=np.angle(z[1:]/z[:-1])/(np.pi/2); print('resid',abs(q-np.round(q)).max()); return (np.round(q).astype(int)%4).tolist()
pl=dib(j['pilot']); T=j['pilot_text']; print(len(pl),len(T)); mp={}
for i,c in zip(pl,T[-len(pl):]): assert mp.setdefault(i,c)==c
print(mp); t=''.join(mp[v] for v in dib(j['target'])); A1=bytes(int(t[i:i+4],4) for i in range(0,len(t),4)); print(A1)
J=obs(b); n=J['width']**2; kn={int(u):v for u,v in J['known'].items()}; un=[i for i in range(n) if i not in kn]
s,nl=solve_mod([[int(u in q['cells']) for u in un]+[(q['parity']+sum(kn.get(c,0) for c in q['cells']))%2] for q in J['parities']],2); print('null',nl)
kn.update(zip(un,s)); A2=''.join(str(kn[i]) for i in range(n)); print('crc',[zlib.crc32(A2.encode())==v for q,v in J.items() if 'crc' in q])
finish(4,[A1.decode(),A2])
