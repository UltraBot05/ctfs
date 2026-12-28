import struct, json, base64, zlib, hashlib
raw=open('rec10.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
es=recs[0]; card=es['observations'][0]['json']
BB=card['block_bytes']; DL=card['data_lanes']; SHA=card['archive_sha256']; SIZE=card['size']
shards=[]
for o in es['observations']:
    if 'base64' not in o: continue
    b=base64.b64decode(o['base64'])
    stripe=struct.unpack('>H',b[:2])[0]; lane=b[2]; block=b[3:3+BB]; crc=struct.unpack('>I',b[3+BB:3+BB+4])[0]
    assert (zlib.crc32(b[:3+BB])&0xffffffff)==crc, ('crc fail',o['name'])
    shards.append((stripe,lane,block))
# group by stripe
from collections import defaultdict
st=defaultdict(dict)
for s,l,bl in shards: st[s][l]=bl
stream=b''
for s in sorted(st):
    lanes=st[s]
    present=set(lanes)
    alll=set(range(DL+1))
    missing=alll-present
    if missing:
        m=missing.pop()
        x=bytearray(BB)
        for l,bl in lanes.items():
            for k in range(BB): x[k]^=bl[k]
        lanes[m]=bytes(x)  # since parity = XOR of all data; missing = XOR of rest
    for l in range(DL):
        stream+=lanes[l]
arch=stream.rstrip(b'\x00')
print('archive len',len(arch),'expect',SIZE,'sha ok',hashlib.sha256(arch).hexdigest()==SHA)
assert hashlib.sha256(arch).hexdigest()==SHA
ans=arch[256:256+48].decode('ascii')
open('ans19.txt','w').write(ans); print('ANSWER',ans)
