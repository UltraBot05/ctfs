import struct, json, base64, numpy as np, zlib
raw=open('rec11.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
sc=recs[1]; obs={o['name']:o for o in sc['observations']}
C=sc['observations']
card={k:v for o in sc['observations'] if isinstance(o.get('json'),dict) for k,v in o['json'].items()}
def wav(nm):
    b=base64.b64decode(obs[nm]['base64']); return np.frombuffer(b[44:],'<i2').astype(float)
tr=wav('training.wav'); rec=wav('recording.wav'); fs=8000
TS=card['training_symbols']; NTS=card['nominal_training_samples']; CAND=card['nominal_frequency_candidates']
ALPHA=card['alphabet']; SYNC=card['sync']; DELTAS=card['actual_duration_delta_candidates']
SI=card['start_interval']; NPAY=card['payload_symbols']
seg=len(tr)/len(TS); factor=seg/NTS
print('factor',factor,'seg',seg)
# goertzel energy at actual freq = nom/factor
def energies(sig,a,b):
    x=sig[int(a):int(b)]; n=np.arange(len(x)); E=[]
    for f in CAND:
        fa=f/factor; c=np.exp(-1j*2*np.pi*fa/fs*n); E.append(abs((x*c).sum()))
    return np.array(E)
# measure codebook from training
book={}  # char -> (lownom,highnom)
for i,ch in enumerate(TS):
    a=i*seg; E=energies(tr,a+seg*0.2,a+seg*0.8)
    top2=sorted(np.argsort(E)[-2:])
    book[ch]=(CAND[top2[0]],CAND[top2[1]])
rev={v:k for k,v in book.items()}
assert len(rev)==32,('dup pairs',len(rev))
# decode main: symbols alternate short/long; short_nom=NTS, long_nom=NTS+delta; actual=nom*factor
N=len(rec)
def decode(start,delta,firstlong,nsym):
    out='';pos=float(start);fl=firstlong
    Sa=NTS*factor; La=(NTS+delta)*factor
    for k in range(nsym):
        d=La if fl else Sa
        a=pos+d*0.25; b=pos+d*0.75
        if int(b)>=N: return None
        E=energies(rec,a,b); top2=tuple(sorted(np.argsort(E)[-2:]))
        pair=(CAND[top2[0]],CAND[top2[1]])
        out+=rev.get(pair,'?'); pos+=d; fl=not fl
    return out
sol=None
for delta in DELTAS:
    for fl in (False,True):
        for start in range(SI[0],SI[1]+1):
            d=decode(start,delta,fl,len(SYNC))
            if d==SYNC:
                full=decode(start,delta,fl,len(SYNC)+NPAY+7)
                if not full or '?' in full: continue
                payload=full[len(SYNC):len(SYNC)+NPAY]; crcd=full[len(SYNC)+NPAY:]
                val=0
                for c in crcd: val=val*32+ALPHA.index(c)
                if (val&0xffffffff)==(zlib.crc32(payload.encode())&0xffffffff):
                    sol=(start,delta,fl,payload); print('SOLVED',start,delta,fl); break
        if sol: break
    if sol: break
assert sol,'no CRC-valid decode'
payload=sol[3]
pairs=','.join('%d/%d'%book[ch] for ch in ALPHA)
ans=payload+'|'+pairs
open('ans22.txt','w').write(ans); print('ANSWER',ans)
