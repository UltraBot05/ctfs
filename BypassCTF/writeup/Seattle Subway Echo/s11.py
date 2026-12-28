import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
import struct,base64,zlib,numpy as np
a,b=load(11); good={}
for o in a['observations']:
    if 'base64' not in o: card=o['json']; continue
    d=base64.b64decode(o['base64']); s,pc,n,c=struct.unpack('>HIHI',d[:12]); k=(pc^s*41)&255; q=0; r=bytearray()
    for x in d[12:]: q^=x^k; r.append(q)
    if len(r)==n and zlib.crc32(r)==c: good[s,pc]=(bytes(r),c)
out=b'';pc=0;s=0
while (s,pc) in good: r,pc=good[s,pc]; out+=r; s+=1
print(s,len(out),pc==card['terminal_crc'],hashlib.sha256(out).hexdigest()==card['archive_sha256']); A1=out[256:304].decode()
j=obs(b); N=j['block_samples']; bn=j['bins']
def sy(x):
    f=abs(np.fft.rfft(np.array(x,float).reshape(-1,N),axis=1))[:,bn]; r=f/f.max(1)[:,None]; print(np.sort(r.ravel())[[0,-1]],r[(r>.2)].min(),r[r<=.5].max())
    return [tuple(v) for v in (r>.5).tolist()]
P=sy(j['pilot']); assert len(set(P))==32; mp=dict(zip(P,j['alphabet']))
finish(11,[A1,''.join(mp[v] for v in sy(j['target']))])
