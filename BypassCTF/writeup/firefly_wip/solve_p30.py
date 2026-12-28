import struct, json, hashlib, numpy as np
raw=open('rec15.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
ca=recs[1]['observations'][0]['json']
pilot=np.array(ca['pilot'],float); rec=np.array(ca['recording'],float); AL=ca['alphabet']; TSHA=ca['answer_sha256']
def chirp(s,L):
    t=np.arange(L); ph=14.0*t/L+0.5*s*t*t/(L*L); return np.exp(2j*np.pi*ph)
def corr(sig,p,s,L):
    if p+L>len(sig) or p<0: return -1
    seg=sig[p:p+L]; r=chirp(s,L)
    return abs(np.vdot(r,seg))/(np.linalg.norm(seg)*np.sqrt(L)+1e-9)
def best_sym(sig,p,slopes=range(-16,17)):
    best=None
    for s in slopes:
        for L in range(79,98):
            c=corr(sig,p,s,L)
            if best is None or c>best[0]: best=(c,s,L)
    return best
# calibrate per-symbol (slope,L) from pilot in alphabet order, with boundary refine + distinct slopes
p=0; tpl={}
for i in range(32):
    used=set(v[0] for v in tpl.values())
    allowed=[s for s in range(-16,17) if s not in used]
    best=None
    for s in allowed:
        for L in range(79,98):
            for dp in (-3,-2,-1,0,1,2,3):
                c=corr(pilot,p+dp,s,L)
                if best is None or c>best[0]: best=(c,s,L,dp)
    c,s,L,dp=best; tpl[AL[i]]=(s,L); p=p+dp+L
print('slopes',[tpl[ch][0] for ch in AL],'distinct',len(set(tpl[ch][0] for ch in AL)))
# precompute reverse: decode by testing all templates with small boundary search
def decode(sig):
    p=0; out=[]
    while p<=len(sig)-79:
        best=None
        for ch,(s,L) in tpl.items():
            for dp in (-2,-1,0,1,2):
                c=corr(sig,p+dp,s,L)
                if best is None or c>best[0]: best=(c,ch,s,L,dp)
        c,ch,s,L,dp=best; out.append((ch,c)); p=p+dp+L
    return out
# sanity on pilot
pd=decode(pilot); print('pilot decode',''.join(c[0] for c in pd)[:40],'min',round(min(c[1] for c in pd),2))
rd=decode(rec); msg=''.join(c[0] for c in rd)
print('rec msg',msg,'min',round(min(c[1] for c in rd),2))
ok=hashlib.sha256(msg.encode()).hexdigest()==TSHA
print('sha ok',ok)
if ok: open('ans30.txt','w').write(msg); print('ANSWER',msg)
