exec(open('r.py').read())
n,R,J=cur()
o={x['name']:x for x in R[0]['observations']}; c=o['terminal-card.json']['json']
sr,T=wav(o['training.wav']['base64']); T=T[:,0]; sr,M=wav(o['recording.wav']['base64']); M=M[:,0]
al=c['alphabet']
nz=np.nonzero(np.abs(T)>50)[0]; print(sr,len(T),nz[0],nz[-1],len(M))
dur=len(T)/32; fac=dur/640; print(dur,fac)
freqs=c['nominal_frequency_candidates']
def top2(seg):
    pw=np.array([power(seg,f/fac,sr) for f in freqs]); i=np.argsort(pw)[::-1][:2]
    return tuple(sorted(freqs[k] for k in i)), pw[i].sum()/len(seg)
book={}
for k,ch in enumerate(c['training_symbols']):
    book[ch]=top2(T[round(k*dur):round((k+1)*dur)])[0]
assert len(set(book.values()))==32
inv={v:k for k,v in book.items()}
def decode(s,d,first,cnt):
    t=s;out=''
    for q in range(cnt):
        L=dur+d*((q+first)%2)
        seg=M[round(t):round(t+L)]
        if len(seg)<L-2: return out+'?'
        out+=inv.get(top2(seg)[0],'?');t+=L
    return out
def run():
    for d in c['actual_duration_delta_candidates']:
        for first in (0,1):
            for s in range(c['start_interval'][0],c['start_interval'][1]+1,8):
                if decode(s,d,first,6)!=c['sync']: continue
                t=decode(s,d,first,77)
                if '?' in t: continue
                v=0
                for ch in t[70:]: v=v*32+al.index(ch)
                if v==zlib.crc32(t[6:70].encode()): print('crc',d,first,s,t); return t[6:70]
pay=run()
a1=pay+'|'+','.join('%d/%d'%book[ch] for ch in al)
o={x['name']:x for x in R[1]['observations']}; k=o['card.json']['json']
lanes=[base64.b64decode(o['lanes/%d.bin'%i]['base64']) for i in range(8)]
cal=[(bytes.fromhex(a),bytes.fromhex(b)) for a,b in k['calibration']]
m=[]
for col in range(8):
    sc=sorted(((v,src,mk) for src in range(8) for mk,v in [collections.Counter(a[src]^b[col] for a,b in cal).most_common(1)[0]]),reverse=True); print(col,sc[:2]); m.append(sc[0][1:])
out=bytearray()
for w in range(len(lanes[0])):
    word=[0]*8
    for col,(src,mk) in enumerate(m): word[src]=lanes[col][w]^mk
    out+=bytes(word)
out=bytes(out[:k['size']]); print(len(out),hashlib.sha256(out).hexdigest()==k['archive_sha256'])
save(a1,out[256:304].decode())
