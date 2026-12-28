import struct, re
import numpy as np
d=open('decoded_Firefly_Radio_Silence.wav','rb').read()
ch={}; off=12
while off+8<=len(d):
    cid=d[off:off+4];csz=struct.unpack('<I',d[off+4:off+8])[0]
    ch[cid]=d[off+8:off+8+csz];off+=8+csz+(csz&1)
A=np.frombuffer(ch[b'data'],'<i2').astype(float).reshape(-1,2)
fs=8000; x=A[:,0]; N=len(x)
rows=[678,750,834,918]; cols=[1178,1302,1442,1594]; freqs=rows+cols
n=np.arange(N)
Cf=np.array([np.concatenate([[0],np.cumsum(x*np.exp(-1j*2*np.pi*f/fs*nn)) ]) for f,nn in [(f,n) for f in freqs]])
def rawpair(a,b):
    seg=Cf[:,b]-Cf[:,a]; e=(seg.real**2+seg.imag**2)
    return int(np.argmax(e[:4]))*4+int(np.argmax(e[4:]))

# gaps
w=80
rms=np.array([np.sqrt((x[i:i+w]**2).mean()) for i in range(0,N-w,w)])
thr=rms.max()*0.25
gaps=[]; i=0
while i<len(rms):
    if rms[i]<thr:
        j=i
        while j<len(rms) and rms[j]<thr: j+=1
        if (j-i)*w>=120: gaps.append((i*w,j*w))
        i=j
    else:i+=1
# segments between gaps
segs=[]
for k in range(len(gaps)-1):
    s=gaps[k][1]; e=gaps[k+1][0]
    if e-s>400: segs.append((s,e))
print("segments:",[(s,e,e-s) for s,e in segs])

def seg_symbols(s,e):
    # pair-change boundaries inside [s,e], split long runs by 540
    W=100;hop=10
    pos=np.arange(s,e-W,hop)
    pr=np.array([rawpair(i,i+W) for i in pos])
    runs=[];i=0
    while i<len(pr):
        j=i
        while j<len(pr) and pr[j]==pr[i]: j+=1
        runs.append((pr[i],pos[i],pos[j-1]+W)); i=j
    clean=[r for r in runs if (r[2]-r[1])>=180]
    merged=[]
    for r in clean:
        if merged and merged[-1][0]==r[0]: merged[-1]=(r[0],merged[-1][1],r[2])
        else: merged.append(list(r))
    outs=[]
    for p,a,b in merged:
        dur=b-a; nn=max(1,round(dur/540)); sub=dur/nn
        for q in range(nn):
            c0=int(a+q*sub+sub*0.25); c1=int(a+(q+1)*sub-sub*0.25)
            outs.append(rawpair(c0,c1))
    return outs

pilot=seg_symbols(*segs[0])
print("pilot raw pairs (len %d):"%len(pilot), pilot)
# map: label i -> pilot[i]; invert
if len(pilot)>=16:
    pilot16=pilot[:16]
    raw2label={}
    for lbl,rp in enumerate(pilot16): raw2label[rp]=lbl
    print("distinct in pilot16:", len(set(pilot16)))
    HEX='0123456789ABCDEF'
    def dec_seg(s,e):
        return ''.join(HEX[raw2label[r]] if r in raw2label else '?' for r in seg_symbols(s,e))
    for idx,(s,e) in enumerate(segs):
        st=dec_seg(s,e)
        print(f"seg{idx} ({e-s}samp, {len(st)}sym): {st[:50]}  syncDABCA1@{st.find('DABCA1')}")
