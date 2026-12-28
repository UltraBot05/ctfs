import sys,struct,json,hashlib,zlib,base64,numpy as np
S=sys.argv[1]
d=open(S+'/out/1.bin','rb').read();p=12;c={}
while p+8<=len(d):
    n=struct.unpack('<I',d[p+4:p+8])[0]; c[d[p:p+4]]=d[p+8:p+8+n]; p+=8+n+(n&1)
x=np.frombuffer(c[b'data'],'<i2').astype(float).reshape(-1,384)
f=abs(np.fft.rfft(x,axis=1)); s=list(zip(f[:,12:20].argmax(1).tolist(),f[:,32:40].argmax(1).tolist()))
m=dict(zip(s[:32],'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567')); assert len(m)==32
t=''.join(m[q] for q in s[32:]); disp=base64.b32decode(t+'='*(-len(t)%8))
assert zlib.crc32(disp)==json.loads(c[b'ecOR'])['dispatch_crc']
A=c[b'ecAR'];p=0;cts=[]
while p<len(A):
    n=struct.unpack('>I',A[p:p+4])[0]; cts.append(A[p+4:p+4+n]); p+=4+n
def dec(i,prev):
    ct=cts[i-1]; k=hashlib.shake_256(b'EC'+struct.pack('>I',i)+prev).digest(len(ct))
    return zlib.decompress(bytes(a^b for a,b in zip(ct,k)))
def records(b):
    assert b[:4]==b'LNP3',b[:80]; p=4;r=[]
    while p<len(b):
        n=struct.unpack('<I',b[p:p+4])[0]; r.append(json.loads(b[p+4:p+4+n])); p+=4+n
    return r
if __name__=='__main__':
    print(disp,[len(q) for q in cts]); b=dec(1,disp); open(S+'/out/s1.bin','wb').write(b); r=records(b); print(len(b),len(r))
    for q in r[:3]: print(json.dumps(q)[:5000]);print()
    for q in r[3:]: print(json.dumps(q)[:600]);print()
