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
durs=[NOM[0]*factor,NOM[1]*factor]
def eng(a,b):
    el=np.array([abs(Cl[j][b]-Cl[j][a]) for j in range(4)])
    eh=np.array([abs(Ch[j][b]-Ch[j][a]) for j in range(8)])
    return el,eh
def decode_resync(start):
    pos=float(start); longf=True; out=''
    for k in range(6+NPAY+7):
        dur=durs[1] if longf else durs[0]
        # search local offset to maximize captured energy
        bestd=None;bestoff=0
        for off in range(-25,26):
            a=int(pos+off+dur*0.2); b=int(pos+off+dur*0.8)
            if a<0 or b>=N: continue
            el,eh=eng(a,b); s=el.max()+eh.max()
            if bestd is None or s>bestd: bestd=s;bestoff=off
        a=int(pos+bestoff+dur*0.2); b=int(pos+bestoff+dur*0.8)
        el,eh=eng(a,b); out+=ALPHA[int(np.argmax(el))*8+int(np.argmax(eh))]
        pos+=bestoff+dur; longf=not longf
    return out
# find start giving sync, then full decode
for start in range(360,400):
    pos=float(start)
    # quick sync check with resync
    s=decode_resync(start)
    if s[:6]==SYNC:
        payload=s[6:6+NPAY]; crcd=s[6+NPAY:]
        val=0
        for ch in crcd: val=val*32+ALPHA.index(ch)
        ok=val==(zlib.crc32(payload.encode())&0xffffffff)
        print('start',start,'payload',payload,'CRC',ok)
        if ok: open('ans9.txt','w').write(payload); print('ANSWER:',payload); break
