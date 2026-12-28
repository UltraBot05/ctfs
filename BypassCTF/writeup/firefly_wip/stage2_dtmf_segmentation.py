import struct
import numpy as np
d=open('decoded_Firefly_Radio_Silence.wav','rb').read()
ch={}; off=12
while off+8<=len(d):
    cid=d[off:off+4];csz=struct.unpack('<I',d[off+4:off+8])[0]
    ch[cid]=d[off+8:off+8+csz];off+=8+csz+(csz&1)
A=np.frombuffer(ch[b'data'],'<i2').astype(float).reshape(-1,2)
fs=8000;x=A[:,0];N=len(x)
rows=[678,750,834,918]; cols=[1178,1302,1442,1594]; freqs=rows+cols
n=np.arange(N)
Cf=np.array([np.concatenate([[0],np.cumsum(x*np.exp(-1j*2*np.pi*f/fs*n))]) for f in freqs])
G=8
def cell(p,L):
    a=p+G;b=p+L-G
    seg=Cf[:,b]-Cf[:,a]; e=(seg.real**2+seg.imag**2)
    r=int(np.argmax(e[:4]));c=int(np.argmax(e[4:]))
    return (r,c), e[:4][r]+e[4:][c]
# gaps
w=80
rms=np.array([np.sqrt((x[i:i+w]**2).mean()) for i in range(0,N-w,w)])
thr=rms.max()*0.25
gaps=[];i=0
while i<len(rms):
    if rms[i]<thr:
        j=i
        while j<len(rms) and rms[j]<thr:j+=1
        if (j-i)*w>=120: gaps.append((i*w,j*w))
        i=j
    else:i+=1
segs=[(gaps[k][1],gaps[k+1][0]) for k in range(len(gaps)-1) if gaps[k+1][0]-gaps[k][1]>400]

Ls=(480,600)
def mldp(s,e):
    NEG=-1e30
    span=e-s+200
    dp=np.full(span,NEG); par=np.full(span,-1,dtype=np.int64); sm=np.full(span,-1,dtype=np.int64)
    for st in range(0,220,4): dp[st]=0.0
    for p in range(span):
        if dp[p]<=NEG: continue
        base=dp[p]
        for L in Ls:
            q=p+L
            if q>=span or s+q>e+120: continue
            rc,cap=cell(s+p,L)
            v=base+cap
            if v>dp[q]:
                dp[q]=v; par[q]=p; sm[q]=rc[0]*4+rc[1]
    # best end: local positions mapping to absolute in [e-200,e+120]
    cand=[q for q in range(span) if dp[q]>NEG and (e-200)<=s+q<=(e+120)]
    if not cand: return None
    endp=max(cand,key=lambda q:dp[q])
    syms=[];q=endp
    while par[q]>=0:
        syms.append((sm[q]//4, sm[q]%4)); q=par[q]
    return list(reversed(syms))

for idx,(s,e) in enumerate(segs):
    sy=mldp(s,e)
    tag='pilot' if idx==0 else f'pkt{idx}'
    print(tag,'nsym',len(sy) if sy else None,'first7',sy[:7] if sy else None)
