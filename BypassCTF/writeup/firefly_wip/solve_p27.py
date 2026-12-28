import struct, json, base64, hashlib
raw=open('rec14.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
tb=recs[0]; card={k:v for o in tb['observations'] if isinstance(o.get('json'),dict) for k,v in o['json'].items()}
SHA=card['archive_sha256']; SIZE=card['size']; samples=card['samples']; NP=card['planes']
obs={o['name']:o for o in tb['observations']}
def bit(b,k): return (b>>k)&1
# recover: exported bit e = source bit pi[e] ^ mask[e]
pi=[0]*8; mask=[0]*8
for e in range(8):
    best=None
    for c in range(8):
        for p in (0,1):
            m=sum(1 for s,x in samples if bit(x,e)==(bit(s,c)^p))
            if best is None or m>best[0]: best=(m,c,p)
    pi[e]=best[1]; mask[e]=best[2]
assert sorted(pi)==list(range(8)),('not bijection',pi)
print('pi',pi,'mask',mask)
# decode planes
def rle(data):
    out=[]; i=0
    while i<len(data):
        b=data[i]; cnt=struct.unpack('<I',data[i+1:i+5])[0]; i+=5
        out.extend([b]*cnt)
    return out
planes=[]
for e in range(NP):
    d=base64.b64decode(obs['planes/%d.rle'%e]['base64']); planes.append(rle(d))
N=len(planes[0]); assert all(len(p)==N for p in planes),[len(p) for p in planes]
src=bytearray(N)
for idx in range(N):
    sb=0
    for e in range(8):
        eb=planes[e][idx]; s=eb^mask[e]
        sb|=(s<<pi[e])
    src[idx]=sb
arch=bytes(src[:SIZE])
print('sha ok',hashlib.sha256(arch).hexdigest()==SHA)
assert hashlib.sha256(arch).hexdigest()==SHA
ans=arch[256:256+48].decode('ascii'); open('ans27.txt','w').write(ans); print('ANSWER',ans)
