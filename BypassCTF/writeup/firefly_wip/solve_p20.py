import struct, json, base64, zlib, itertools
from collections import defaultdict
raw=open('rec10.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
sm=recs[1]; card=sm['observations'][0]['json']
P=card['field']; DEG=card['degree']; NC=card['value_columns']  # 257,7,20
K=DEG+1  # 8 coeffs
def inv(a): return pow(a%P,P-2,P)
def solve(points):  # list of (x, y) len>=K -> coeffs c0..c_{K-1} using first K, or None
    xs=[p[0] for p in points[:K]]; ys=[p[1] for p in points[:K]]
    # Vandermonde A[i][j]=x_i^j
    A=[[pow(xs[i],j,P) for j in range(K)]+[ys[i]%P] for i in range(K)]
    for c in range(K):
        piv=next((r for r in range(c,K) if A[r][c]%P),None)
        if piv is None: return None
        A[c],A[piv]=A[piv],A[c]
        iv=inv(A[c][c])
        A[c]=[(v*iv)%P for v in A[c]]
        for r in range(K):
            if r!=c and A[r][c]:
                f=A[r][c]; A[r]=[(A[r][k]-f*A[c][k])%P for k in range(K+1)]
    return [A[r][K] for r in range(K)]
def evalp(coef,x):
    r=0
    for c in reversed(coef): r=(r*x+c)%P
    return r
shards=[]
for o in sm['observations']:
    if 'base64' not in o: continue
    b=base64.b64decode(o['base64']); sid=o['name'].split('/')[-1].replace('.bin','')
    tag=b[:10].decode('ascii'); x=b[10]; res=list(struct.unpack('>20H',b[11:11+40]))
    shards.append((sid,tag,x,res))
g=defaultdict(list)
for sid,tag,x,res in shards: g[tag].append((sid,x,res))
badids=[]; frames={}
for tag,lst in g.items():
    found=None
    for ex in itertools.combinations(range(len(lst)),2):
        clean=[lst[j] for j in range(len(lst)) if j not in ex]
        ok=True
        coefs=[]
        for col in range(NC):
            pts=[(e[1],e[2][col]) for e in clean]
            c=solve(pts)
            if c is None: ok=False; break
            if any(evalp(c,x)!=y for x,y in pts): ok=False; break
            coefs.append(c)
        if ok:
            found=(ex,coefs); break
    ex,coefs=found
    badids+=[lst[j][0] for j in ex]
    # build 160-byte frame: rows r=0..7, each 20 bytes = coef r of each col
    blob=bytes(coefs[col][r] for r in range(K) for col in range(NC))
    frames[tag]=blob
# parse frames: [idx][len:1][chars][crc32:4 BE][zeropad]; find idx size by crc
def parse(blob):
    for isz in (1,2,4):
        idx=int.from_bytes(blob[:isz],'big'); L=blob[isz]
        chars=blob[isz+1:isz+1+L]; crc=blob[isz+1+L:isz+1+L+4]
        if len(crc)==4 and struct.unpack('>I',crc)[0]==(zlib.crc32(blob[:isz+1+L])&0xffffffff):
            return idx, chars.decode('ascii')
    return None
chunks=[]
for tag,blob in frames.items():
    r=parse(blob); assert r,('parse fail',tag,blob[:20]); chunks.append(r)
chunks.sort()
text=''.join(c[1] for c in chunks)
ans=text+'|'+','.join(sorted(badids))
open('ans20.txt','w').write(ans); print('ANSWER',ans)
print('chunk idxs',[c[0] for c in chunks],'nbad',len(badids))
