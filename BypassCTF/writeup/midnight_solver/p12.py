exec(open('r.py').read())
n,R,J=cur()
o={x['name']:x['json'] for x in R[0]['observations']}
cap=o['capture.json'];cal=o['codebook-calibration.json']
def code(v):
    d=[v>>3&1,v>>2&1,v>>1&1,v&1]; w=[0]*8
    w[3],w[5],w[6],w[7]=d
    for p in (1,2,4): w[p]=sum(w[i] for i in range(1,8) if i&p and i!=p)&1
    return w[1:]
m=[]
for j in range(7):
    sc,i,k=max((sum(code(v)[i]^k==b[j] for v,b in cal['training']),i,k) for i in range(7) for k in (0,1)); m.append((i,k))
assert len({i for i,_ in m})==7
tag={x['tag']:x['actual_plane'] for x in cal['plane_tags']}; W=cap['word_count']; bits=cap['bits']
pl={tag[t]:bits[i*W:(i+1)*W] for i,t in enumerate(cap['planes'])}
nib=[]
for w in range(W):
    c=[0]*7
    for j,(i,k) in enumerate(m): c[i]=int(pl[j][w])^k
    s=0
    for pos in range(1,8):
        if c[pos-1]: s^=pos
    if s: c[s-1]^=1
    nib.append(c[2]<<3|c[4]<<2|c[5]<<1|c[6])
B=bytes(nib[i]<<4|nib[i+1] for i in range(0,W,2))
print(zlib.crc32(B[:-4])==int.from_bytes(B[-4:],'big'))
a1=B[:-4].decode()+'|'+','.join(str(i) for i,_ in m)+'|'+''.join(str(k) for _,k in m)
o=R[1]['observations'][0]['json']
F=collections.defaultdict(lambda:collections.defaultdict(set))
for h in o['pages']:
    d=bytes.fromhex(h)
    if zlib.crc32(d[:-4])!=int.from_bytes(d[-4:],'little'): continue
    fid,i,c=struct.unpack('<IBB',d[:6]); F[(fid,c)][i].add(d[6:-4])
L={}
for (fid,c),p in F.items():
    if len(p)<c: continue
    for comb in itertools.product(*[p[i] for i in range(c)]):
        f=b''.join(comb)
        if len(f)==38 and zlib.crc32(f[:-4])==int.from_bytes(f[-4:],'little') and hashlib.blake2s(f[:-16],digest_size=12).digest()==f[-16:-4]:
            L[f[-16:-4]]=(int.from_bytes(f[:2],'little'),f[2:14],f[14:22])
d=bytes.fromhex(o['terminal']);ch=[]
while d!=bytes(12): s,par,pl_=L[d];ch.append(pl_);d=par
out=b''.join(ch[::-1]); print(len(ch),hashlib.sha256(out).hexdigest()==o['answer_sha256'])
save(a1,out.decode())
