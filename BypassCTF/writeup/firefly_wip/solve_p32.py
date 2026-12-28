import struct, json, base64, zlib, hashlib
from collections import Counter
raw=open('rec16.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
tc=recs[1]; obs={o['name']:o for o in tc['observations']}
card=obs['archive-card.json']['json']; cal=obs['codec-calibration.json']['json']
POSS=cal['possible_characters']; WIT=cal['witnesses']
# build initial MTF table: index -> char (majority of 4 obs)
tbl={}
for w in WIT:
    tbl[w['index']]=Counter(w['observations']).most_common(1)[0][0]
N=len(POSS)
table0=[tbl[i] for i in range(N)]
assert sorted(table0)==sorted(POSS),'table not a permutation'
def mtf_decode(indices):
    t=table0[:]; out=[]
    for ix in indices:
        c=t[ix]; out.append(c); t.pop(ix); t.insert(0,c)
    return bytes(out)
def ibwt(L,idx):
    n=len(L); tot=Counter(L); start={}; c=0
    for sym in sorted(tot): start[sym]=c; c+=tot[sym]
    occ=Counter(); lf=[0]*n
    for i in range(n):
        s=L[i]; lf[i]=start[s]+occ[s]; occ[s]+=1
    out=[0]*n; p=idx
    for i in range(n-1,-1,-1): out[i]=L[p]; p=lf[p]
    return bytes(out)
blocks={}  # NN -> (message, crc, prevlow)
files=sorted(k for k in obs if k.startswith('weaves/'))
for fn in files:
    b=base64.b64decode(obs[fn]['base64'])
    crc=struct.unpack('>I',b[0:4])[0]; size=struct.unpack('>H',b[4:6])[0]; prevlow=b[6]
    rs=b[7:]
    if len(rs)%2: continue
    indices=[]
    ok=True
    for j in range(0,len(rs),2):
        cnt=rs[j]; ix=rs[j+1]
        if cnt==0 or ix>=N: ok=False; break
        indices+=[ix]*cnt
    if not ok or len(indices)!=size: continue
    L=mtf_decode(indices)
    for idx in range(size):
        pt=ibwt(L,idx)
        if (zlib.crc32(pt)&0xffffffff)==crc:
            try: s=pt.decode('ascii')
            except: break
            if len(s)>=3 and s[2]=='|':
                nn=s[:2]
                blocks.setdefault(nn,(s[3:],crc,prevlow))
            break
print('nblocks',len(blocks),'keys',sorted(blocks))
# order by chunk index
msg=''.join(blocks['%02d'%i][0] for i in range(16))
print('len',len(msg))
# validate archive sha256 (try a few interpretations)
import hashlib
full_pt=''.join('%02d|'%i+blocks['%02d'%i][0] for i in range(16))
print('sha concat-plaintexts',hashlib.sha256(full_pt.encode()).hexdigest()==card['archive_sha256'])
print('sha messages-only',hashlib.sha256(msg.encode()).hexdigest()==card['archive_sha256'])
open('ans32.txt','w').write(msg); print('ANSWER',msg)
