import struct, json, base64, numpy as np, zlib
raw=open('rec5.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
pc=recs[0]; obs={o['name']:o for o in pc['observations']}
card=obs['receiver-card.json']['json']
ALPHA=card['alphabet']; LOW=card['low_nominal_hz']; HIGH=card['high_nominal_hz']
NOM=card['nominal_pilot_samples']; SYNC=card['sync']; SI=card['start_interval']; NPAY=card['payload_symbols']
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
def prefix(freqs):
    return [np.concatenate([[0],np.cumsum(Sm*np.exp(-1j*2*np.pi*f/fs*n))]) for f in freqs]
def decode(Cl,Ch,durs,start,firstlong,nsym):
    out='';pos=float(start);longf=firstlong
    for k in range(nsym):
        dur=durs[1] if longf else durs[0]
        a=int(pos+dur*0.2);b=int(pos+dur*0.8)
        if b>=N: return None
        el=[abs(Cl[j][b]-Cl[j][a]) for j in range(4)]
        eh=[abs(Ch[j][b]-Ch[j][a]) for j in range(8)]
        out+=ALPHA[int(np.argmax(el))*8+int(np.argmax(eh))]; pos+=dur; longf=not longf
    return out,pos
best=None
for factor in np.arange(1.080,1.125,0.0005):
    sl=[f/factor for f in LOW]; sh=[f/factor for f in HIGH]
    Cl=prefix(sl); Ch=prefix(sh); durs=[NOM[0]*factor,NOM[1]*factor]
    for fl in (False,True):
        for start in range(SI[0],SI[1]+1):
            d=decode(Cl,Ch,durs,start,fl,6)
            if d and d[0]==SYNC:
                best=(factor,fl,start,Cl,Ch,durs); print('SYNC at factor%.4f fl=%d start=%d'%(factor,fl,start)); break
        if best: break
    if best: break
factor,fl,start,Cl,Ch,durs=best
full,_=decode(Cl,Ch,durs,start,fl,6+NPAY+7)
payload=full[6:6+NPAY]; crcd=full[6+NPAY:]
val=0
for ch in crcd: val=val*32+ALPHA.index(ch)
ok=val==(zlib.crc32(payload.encode())&0xffffffff)
print('payload',payload,'crc match',ok)
if ok: open('ans9.txt','w').write(payload); print('ANSWER:',payload)
