import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
import zlib,base64,numpy as np
a,b=load(6); j=obs(a); P=np.array(j['pilot'],float); R=np.array(j['recording'],float); N=len(P)//32; assert len(R)%N==0
P=P.reshape(32,N);R=R.reshape(-1,N); n=np.arange(N); sl=np.arange(-16,17); B=np.exp(-2j*np.pi*(14*n/N+sl[:,None]*n*n/(2*N*N)))
fp=abs(P@B.T).argmax(1).tolist(); fr=abs(R@B.T).argmax(1).tolist(); assert len(set(fp))==32
A1=''.join(j['alphabet'][fp.index(v)] for v in fr)
C=obs(b,0); r=obs(b,1); mp={}
for e in C['examples']:
    for x,y in zip(e['encoded'],base64.b32encode(bytes.fromhex(e['raw'])).decode()): assert mp.setdefault(x,y)==y
print(len(mp)); g={q['order']:q['content'] for q in r if zlib.crc32(q['content'].encode())==q['crc32']}; print(sorted(g),{q['order'] for q in r})
t=''.join(mp[c] for k in sorted(g) for c in g[k]); d=base64.b32decode(t+'='*(-len(t)%8)); print(len(d),hashlib.sha256(d).hexdigest()==C['archive_sha256'])
finish(6,[A1,d[256:304].decode()])
