import struct, json, base64, numpy as np, zlib
raw=open('rec7.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
qc=recs[0]; obs={o['name']:o for o in qc['observations']}
rc=obs['receiver.json']['json']
cap=np.frombuffer(base64.b64decode(obs['capture.i16']['base64']),'<i2').astype(float)
pref=np.concatenate([[0],np.cumsum(cap)])
CODES=[np.array(c) for c in rc['chip_candidates']]; SYNC=rc['sync']; SI=rc['start_interval']; PBYTES=rc['payload_bytes']
BASE=3; P=19; NCHIP=31
NSYNC=len(SYNC)
NPAYBITS=PBYTES*2*7  # 36 bytes * 2 nibbles * 7 bits = 504
NBITS=NSYNC+NPAYBITS
NC=NBITS*NCHIP
widths=np.array([BASE+1 if ((k+1)%P==0) else BASE for k in range(NC)])
cumw=np.concatenate([[0],np.cumsum(widths)])  # offset of chip k from s0
def chipmeans(s0, nchip):
    a=s0+cumw[:nchip]; w=widths[:nchip]; b=a+w
    if b[-1]>len(cap): return None
    return (pref[b]-pref[a])/w
def despread_bits(code,pol,s0,nbits):
    nchip=nbits*NCHIP
    cm=chipmeans(s0,nchip)
    if cm is None: return None
    cm=cm[:nchip].reshape(nbits,NCHIP)
    corr=cm.dot(code)
    return [(1 if pol*v>0 else 0) for v in corr]
def ham_correct(cw):
    p=[0]+cw
    s1=p[1]^p[3]^p[5]^p[7]; s2=p[2]^p[3]^p[6]^p[7]; s4=p[4]^p[5]^p[6]^p[7]
    syn=s1+2*s2+4*s4
    if syn and syn<=7: p[syn]^=1
    return [p[3],p[5],p[6],p[7]]
def decode_payload(bits):
    pay=bits[NSYNC:]; ncw=len(pay)//7
    nibs=[ham_correct([pay[pp*ncw+j] for pp in range(7)]) for j in range(ncw)]
    bf=[b for nb in nibs for b in nb]
    return bytes(int(''.join(map(str,bf[i:i+8])),2) for i in range(0,len(bf)//8*8,8))
found=[]
for ci,code in enumerate(CODES):
    for pol in (1,-1):
        for s0 in range(SI[0],SI[1]+1):
            b=despread_bits(code,pol,s0,NSYNC)
            if b and ''.join(map(str,b))==SYNC: found.append((ci,pol,s0))
print('sync-matching frames',found)
for ci,pol,s0 in found:
    bits=despread_bits(CODES[ci],pol,s0,NBITS)
    if not bits: continue
    data=decode_payload(bits)
    msg=data[:32]; crc=data[32:36]
    ok=struct.unpack('>I',crc)[0]==(zlib.crc32(msg)&0xffffffff)
    print('code',ci,'pol',pol,'s0',s0,'CRC',ok,'msg',msg)
    if ok: open('ans13.txt','w').write(msg.decode('ascii')); print('ANSWER',msg.decode('ascii'))
