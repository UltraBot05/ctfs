import sys,struct,json,hmac,hashlib,zlib,os
from fractions import Fraction as F
import numpy as np
def chunks(d):
    p=12;r={}
    while p+8<=len(d):
        n=struct.unpack('<I',d[p+4:p+8])[0]; r[d[p:p+4]]=d[p+8:p+8+n]; p+=8+n+(n&1)
    return r
def token(c,cfg):
    y=np.frombuffer(c[b'data'],'<i2').reshape(-1,2).astype(int).tolist(); out=[]
    for s in sorted(cfg['capture']['segments'],key=lambda s:s['segment']):
        Y=y[s['start_frame']:s['start_frame']+s['frames']]
        (t0,c0,a0),(t1,c1,a1)=s['calibration_impulses']
        D=range(14); H=[[[0,0],[0,0]] for _ in D]
        for d in D:
            for m in (0,1): H[d][m][c0]=F(Y[t0+d][m],a0); H[d][m][c1]=F(Y[t1+d][m],a1)
        (a,b),(e,f)=H[0]; det=a*f-b*e; X=[]
        for t in range(len(Y)):
            r=[Y[t][m]-sum(H[d][m][k]*X[t-d][k] for d in range(1,min(13,t)+1) for k in (0,1) if X[t-d][k]) for m in (0,1)]
            X.append(((f*r[0]-b*r[1])/det,(a*r[1]-e*r[0])/det))
        for i in range(s['symbol_pairs']):
            u,v=X[s['readout_start']+i*s['symbol_stride']]
            assert u%70==0 and v%70==0,(s['segment'],i,u,v)
            h,l=int(u/70)+8,int(v/70)+8; assert 0<=h<16 and 0<=l<16; out.append(h<<4|l)
    return bytes(out).hex()
d=open(sys.argv[1],'rb').read(); n=0
while d[:4]==b'RIFF':
    c=chunks(d); print(n,len(d),{k:len(v) for k,v in c.items()})
    if b'bCFG' not in c: break
    g=json.loads(c[b'bCFG']); A=g['archive']; print(' ',g.get('title'),'|',g['capture'].get('layout','')[:600],'|',g['capture'].get('readout'),'|',{k:v for k,v in A.items()})
    tk=token(c,g); ct=c[g['archive_chunk'].encode()]; key=hashlib.sha256(tk.encode()).digest(); nn=bytes.fromhex(A['nonce'])
    ks=b''.join(hmac.new(key,nn+struct.pack('>I',i),hashlib.sha256).digest() for i in range(len(ct)//32+1))
    d=zlib.decompress(bytes(a^b for a,b in zip(ct,ks)))
    print('  token',tk,'sha ok',hashlib.sha256(d).hexdigest()==A['sha256'],len(d)==A['bytes'])
    n+=1; open(f'{sys.argv[2]}/{n}.bin','wb').write(d)
print(n,d[:300])
