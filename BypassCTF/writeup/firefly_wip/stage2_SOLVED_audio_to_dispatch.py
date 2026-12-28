import struct, numpy as np, zlib
d=open('decoded_Firefly_Radio_Silence.wav','rb').read()
ch={};off=12
while off+8<=len(d):
    cid=d[off:off+4];csz=struct.unpack('<I',d[off+4:off+8])[0]
    ch[cid]=d[off+8:off+8+csz];off+=8+csz+(csz&1)
A=np.frombuffer(ch[b'data'],'<i2').astype(float).reshape(-1,2)
fs=8000
S=A[:,0]-A[:,1]
rows=[678,750,834,918]; cols=[1178,1302,1442,1594]; F=rows+cols
segs=[(160,10080),(10400,64240),(64480,118320),(118720,172400),(172640,226480),
      (226800,280560),(280720,334400),(334800,366960),(367360,421200)]
PMAP={(3,1):0,(2,0):1,(0,3):2,(1,0):3,(0,2):4,(2,2):5,(2,3):6,(1,1):7,
      (0,0):8,(2,1):9,(3,2):10,(0,1):11,(1,3):12,(3,3):13,(1,2):14,(3,0):15}
HEX='0123456789ABCDEF'
n=np.arange(len(S))
Cf=np.array([np.concatenate([[0],np.cumsum(S*np.exp(-1j*2*np.pi*f/fs*n))]) for f in F])
G=8
def cell(p,L):
    a=p+G;b=p+L-G;seg=Cf[:,b]-Cf[:,a];e=seg.real**2+seg.imag**2
    r=int(np.argmax(e[:4]));c=int(np.argmax(e[4:]));return (r,c),e[:4][r]+e[4:][c]
def decode_seg(s,e,Ls=(492,615)):
    NEG=-1e30;span=e-s+200
    dp=np.full(span,NEG);par=np.full(span,-1,np.int64);sm=np.full(span,-1,np.int64)
    for st in range(0,230,3): dp[st]=0.0
    for p in range(span):
        if dp[p]<=NEG: continue
        for L in Ls:
            q=p+L
            if q>=span or s+q>e+140: continue
            rc,cap=cell(s+p,L);v=dp[p]+cap
            if v>dp[q]: dp[q]=v;par[q]=p;sm[q]=rc[0]*4+rc[1]
    cand=[q for q in range(span) if dp[q]>NEG and e-230<=s+q<=e+140];endp=max(cand,key=lambda q:dp[q])
    sy=[];q=endp
    while par[q]>=0: sy.append((sm[q]//4,sm[q]%4));q=par[q]
    return sy[::-1]
sync=[13,10,11,12,10,1]
for i,(s,e) in enumerate(segs):
    sy=decode_seg(s,e)
    digs=[PMAP.get(p,-1) for p in sy]
    head=''.join(HEX[x] if x>=0 else '?' for x in digs[:12])
    print('seg%d nsym %d head %s  sync6=%s'%(i,len(sy),head,''.join(HEX[x] for x in digs[:6])))

def ham_dec(b):
    p1=b[0]^b[2]^b[4]^b[6];p2=b[1]^b[2]^b[5]^b[6];p3=b[3]^b[4]^b[5]^b[6]
    s=p1|p2<<1|p3<<2;b=b[:]
    if s: b[s-1]^=1
    return [b[2],b[4],b[5],b[6]]
def fec_decode(digs, msb=True, colrev=False, outmsb=True):
    data=digs[9:]
    bits=[]
    for n in data:
        bb=[(n>>i)&1 for i in (3,2,1,0)]
        bits+=bb if msb else bb[::-1]
    ncw=len(bits)//7
    out=[]
    for i in range(ncw):
        cw=[bits[j*ncw+i] for j in range(7)]
        if colrev: cw=cw[::-1]
        dd=ham_dec(cw)
        out+=dd if outmsb else dd[::-1]
    out=out[:len(out)//8*8]
    return bytes(int(''.join(map(str,out[i:i+8])),2) for i in range(0,len(out),8))

print('--- FEC decode ---')
allpk=[]
for i,(s,e) in enumerate(segs):
    if i==0: continue
    sy=decode_seg(s,e); digs=[PMAP[p] for p in sy]
    for msb in (True,False):
      for colrev in (False,True):
        for outmsb in (True,False):
          b=fec_decode(digs,msb,colrev,outmsb)
          crcok = len(b)>=8 and struct.unpack('>I',b[-4:])[0]==(zlib.crc32(b[:-4])&0xffffffff)
          if b[:2]==b'NR' or crcok:
            print('seg%d msb%d colrev%d outmsb%d NR=%s CRC=%s'%(i,msb,colrev,outmsb,b[:2]==b'NR',crcok),b[:14].hex())
            break
        else: continue
        break
      else: continue
      break

print('--- reassemble ---')
pkts={}
for i,(s,e) in enumerate(segs):
    if i==0: continue
    sy=decode_seg(s,e); digs=[PMAP[p] for p in sy]
    b=fec_decode(digs)
    assert b[:2]==b'NR'
    idx=b[2]; total=b[3]; scrc=struct.unpack('>I',b[4:8])[0]; ln=b[8]
    data=b[9:9+ln]; crc=struct.unpack('>I',b[9+ln:9+ln+4])[0]
    assert crc==(zlib.crc32(b[:9+ln])&0xffffffff)
    pkts[idx]=(total,scrc,data)
    print('seg%d idx%d total%d len%d scrc%08x'%(i,idx,total,ln,scrc))
total=pkts[0][0]; scrc=pkts[0][1]
stream=b''.join(pkts[k][2] for k in range(total))
print('stream len',len(stream),'crc',hex(zlib.crc32(stream)&0xffffffff),'expect',hex(scrc),'match',zlib.crc32(stream)&0xffffffff==scrc)
disp=zlib.decompress(stream)
print('DISPATCH:',repr(disp))
open('dispatch.bin','wb').write(disp)
