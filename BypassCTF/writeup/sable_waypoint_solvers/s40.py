from drv import *
import base64,collections,zlib as Z
a,b=load(40);a=a['observations.json'];I={z:y for _,y,z in a['probes']}
A1=','.join(str(I[t]) for t in a['target'])
c=b['card.json'];V=collections.defaultdict(collections.Counter)
for e in c['examples']:
    s=base64.b32encode(bytes.fromhex(e['raw'])).decode().rstrip('=')
    if len(s)==len(e['encoded']):
        for x,y in zip(e['encoded'],s):V[x][y]+=1
M={x:v.most_common(1)[0][0] for x,v in V.items()};print(len(M),len(set(M.values())),[v.most_common(2) for v in V.values() if len(v)>1][:4])
R={}
rs=b['records.json'];rs=rs if isinstance(rs,list) else rs['records']
for r in rs:
    if Z.crc32(r['content'].encode())==r['crc32']:R[r['order']]=r['content']
s=''.join(M[x] for k in sorted(R) for x in R[k]);o=base64.b32decode(s+'='*(-len(s)%8))[:c['size']];print(sorted(R),hashlib.sha256(o).hexdigest()==c['archive_sha256'])
go(40,[A1,o[256:304].decode()])
