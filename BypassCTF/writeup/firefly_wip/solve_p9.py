import struct, json, base64, numpy as np, zlib
raw=open('rec5.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
pc=recs[0]
obs={o['name']:o for o in pc['observations']}
card=obs['receiver-card.json']['json']
ALPHA=card['alphabet']; LOW=card['low_nominal_hz']; HIGH=card['high_nominal_hz']
NOM=card['nominal_pilot_samples']; SYNC=card['sync']; SI=card['start_interval']; NPAY=card['payload_symbols']
def wav_stereo(b):
    off=12; data=None; fs=8000
    while off+8<=len(b):
        cid=b[off:off+4]; sz=struct.unpack('<I',b[off+4:off+8])[0]
        if cid==b'fmt ': fs=struct.unpack('<I',b[off+8+4:off+8+8])[0]
        if cid==b'data': data=b[off+8:off+8+sz]
        off+=8+sz+(sz&1)
    a=np.frombuffer(data,'<i2').astype(float).reshape(-1,2); return a,fs
pilot,fs=wav_stereo(base64.b64decode(obs['pilot.wav']['base64']))
msg,_=wav_stereo(base64.b64decode(obs['receiver.wav']['base64']))
Sp=pilot[:,0]-pilot[:,1]; Sm=msg[:,0]-msg[:,1]
# find 2 bursts in pilot via energy
env=np.sqrt(np.convolve(Sp**2,np.ones(64)/64,'same'))
thr=env.max()*0.15
on=env>thr
# segment runs
segs=[]; i=0
while i<len(on):
    if on[i]:
        j=i
        while j<len(on) and on[j]: j+=1
        segs.append((i,j)); i=j
    else: i+=1
segs=[s for s in segs if s[1]-s[0]>200]
print('pilot bursts',segs, 'lens',[e-s for s,e in segs])
d1=segs[0][1]-segs[0][0]; d2=segs[1][1]-segs[1][0]
factor=((d1/NOM[0])+(d2/NOM[1]))/2
print('factor approx',factor)
durs=[NOM[0]*factor, NOM[1]*factor]
sl=[f/factor for f in LOW]; sh=[f/factor for f in HIGH]
def sym_at(x,a,b):
    seg=x[int(a):int(b)]; t=np.arange(len(seg))
    el=[abs(np.sum(seg*np.exp(-1j*2*np.pi*f/fs*t))) for f in sl]
    eh=[abs(np.sum(seg*np.exp(-1j*2*np.pi*f/fs*t))) for f in sh]
    return int(np.argmax(el)),int(np.argmax(eh))
def decode(start, firstlong, nsym):
    out=''; pos=start; longf=firstlong
    for k in range(nsym):
        dur=durs[1] if longf else durs[0]
        a=pos+dur*0.2; b=pos+dur*0.8
        if b>len(Sm): return None
        r,c=sym_at(Sm,a,b); out+=ALPHA[r*8+c]
        pos+=dur; longf=not longf
    return out,pos
best=None
for start in range(SI[0],SI[1]+1,2):
    for fl in (False,True):
        d=decode(start,fl,6)
        if d and d[0]==SYNC:
            best=(start,fl); break
    if best: break
print('sync found at',best)
start,fl=best
full,endpos=decode(start,fl,6+NPAY+7)
sync6=full[:6]; payload=full[6:6+NPAY]; crcd=full[6+NPAY:]
print('payload',payload)
# verify crc: 7 base32 digits MSB first = crc32 of 48-sym message
val=0
for ch in crcd: val=val*32+ALPHA.index(ch)
print('crc from digits',val,'crc of payload',zlib.crc32(payload.encode())&0xffffffff,'match',val==(zlib.crc32(payload.encode())&0xffffffff))
open('ans9.txt','w').write(payload)
print('ANSWER:',payload)
