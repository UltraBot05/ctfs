import re,zlib,struct,collections,hashlib,itertools
a=open('archive.bin','rb').read(); head=a[6:38]
def recs(t,n):
    out=[];bad=0
    for x in range(0,len(a),512):
        if a[x:x+4]!=t: continue
        r=a[x:x+n]
        if zlib.crc32(r)==struct.unpack('>I',a[x+n:x+n+4])[0]: out.append(r[4:])
        else: bad+=1
    print(t,len(out),'bad',bad,'tailzero',all(not any(a[x+n+4:x+512]) for x in range(512,len(a),512) if a[x:x+4]==t))
    return out
H=[struct.unpack('>HI8s32s32s',r) for r in recs(b'HIX2',82)]
F=[struct.unpack('>BI16s',r) for r in recs(b'PLF2',25)]
C=[struct.unpack('>BII',r) for r in recs(b'CLK2',13)]
print(H[0][:2],F[0][:2],C[:6])
frs=list({f[2] for f in F})
chain=[];h=head
while True:
    m=[r for r in H if r[4]==h]
    if not m: break
    seq,tick,i,prev,d=m[0]
    pre=struct.pack('>HI',seq,tick)+i+prev
    base=hashlib.sha256(pre)
    sols=[]
    for A in frs:
        for B in frs:
            p=bytes(x^y for x,y in zip(A+B,prev)) if False else (int.from_bytes(A+B,'big')^int.from_bytes(prev,'big')).to_bytes(32,'big')
            s=base.copy();s.update(p)
            if s.digest()==d: sols.append(p)
        if sols: break
    assert sols,seq
    chain.append((seq,tick,i,sols[0],prev));h=prev
    if len(chain)>200: break
chain.reverse()
print(len(chain),h.hex())
parts={}
for seq,tick,i,p,_ in chain:
    if p[:1]==b'D': parts[p[1]]=p[3:3+p[2]]
    else: print(seq,p[:8])
s=b''.join(parts[k] for k in sorted(parts))
print(sorted(parts))
disp=zlib.decompress(s); print(disp); open('dispatch.bin','wb').write(disp)
