import struct, json, base64, numpy as np, zlib
raw=open('rec5.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
pc=recs[0]; obs={o['name']:o for o in pc['observations']}
card=obs['receiver-card.json']['json']
ALPHA=card['alphabet']; LOW=card['low_nominal_hz']; HIGH=card['high_nominal_hz']
NOM=card['nominal_pilot_samples']; SYNC=card['sync']; NPAY=card['payload_symbols']
def wav(b):
    off=12;data=None;fs=8000
    while off+8<=len(b):
        cid=b[off:off+4];sz=struct.unpack('<I',b[off+4:off+8])[0]
        if cid==b'fmt ':fs=struct.unpack('<I',b[off+12:off+16])[0]
        if cid==b'data':data=b[off+8:off+8+sz]
        off+=8+sz+(sz&1)
    return np.frombuffer(data,'<i2').astype(float).reshape(-1,2),fs
msg,fs=wav(base64.b64decode(obs['receiver.wav']['base64']))
Sm=msg[:,0]-msg[:,1]; N=len(Sm); n=np.arange(N)
factor=1.05
sl=[f/factor for f in LOW]; sh=[f/factor for f in HIGH]
Cl=[np.concatenate([[0],np.cumsum(Sm*np.exp(-1j*2*np.pi*f/fs*n))]) for f in sl]
Ch=[np.concatenate([[0],np.cumsum(Sm*np.exp(-1j*2*np.pi*f/fs*n))]) for f in sh]
SHORT=round(NOM[0]*factor); LONG=round(NOM[1]*factor)
NS=6+NPAY+7
def cell(p,dur):
    a=int(p+dur*0.2); b=int(p+dur*0.8)
    if a<0 or b>=N: return None
    el=np.array([abs(Cl[j][b]-Cl[j][a]) for j in range(4)])
    eh=np.array([abs(Ch[j][b]-Ch[j][a]) for j in range(8)])
    sym=ALPHA[int(np.argmax(el))*8+int(np.argmax(eh))]
    return el.max()+eh.max(), sym
def run(start, firstlong, jit=20):
    # beam: list of (pos, energy, string)
    beam=[(float(start),0.0,'')]
    for k in range(NS):
        base = (LONG if firstlong else SHORT) if k%2==0 else (SHORT if firstlong else LONG)
        nb={}
        for pos,en,s in beam:
            for dd in range(-jit,jit+1,2):
                dur=base+dd
                r=cell(pos,dur)
                if r is None: continue
                e2,sym=r; np_=pos+dur
                key=round(np_/3)
                cand=(np_,en+e2,s+sym)
                if key not in nb or cand[1]>nb[key][1]: nb[key]=cand
        beam=sorted(nb.values(),key=lambda x:-x[1])[:60]
    return beam
sols=[]
for fl in (True,False):
  for start in range(360,400):
    beam=run(start,fl)
    for pos,en,s in beam:
        if s[:6]==SYNC:
            payload=s[6:6+NPAY]; crcd=s[6+NPAY:]
            val=0
            for ch in crcd: val=val*32+ALPHA.index(ch)
            if val==(zlib.crc32(payload.encode())&0xffffffff):
                print('SOLVED fl',fl,'start',start,'payload',payload)
                open('ans9.txt','w').write(payload); sols.append(payload)
    if sols: break
  if sols: break
if not sols: print('no CRC-valid solution in beam')
