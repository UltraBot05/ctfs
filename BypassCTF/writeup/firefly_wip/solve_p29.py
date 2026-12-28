import struct, json, hashlib
raw=open('rec15.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
rb=recs[0]['observations'][0]['json']
probes=rb['probes']; target=rb['target']; TSHA=rb['answer_sha256']
def bit(x,k): return (x>>k)&1
pi=[0]*32; mask=[0]*32
for e in range(32):
    best=None
    for c in range(32):
        for p in (0,1):
            m=sum(1 for inx,outx in probes if bit(outx,e)==(bit(inx,c)^p))
            if best is None or m>best[0]: best=(m,c,p)
    pi[e]=best[1]; mask[e]=best[2]
assert sorted(pi)==list(range(32)),('not bijection',pi)
# invert: in bit pi[e] = out bit e ^ mask[e]
msg=bytearray()
for outx in target:
    inx=0
    for e in range(32):
        b=bit(outx,e)^mask[e]; inx|=(b<<pi[e])
    msg+=struct.pack('<I',inx)
s=bytes(msg).rstrip(b'\x00')
for cand in (s, bytes(msg)):
    if hashlib.sha256(cand).hexdigest()==TSHA:
        a=cand.decode('ascii'); open('ans29.txt','w').write(a); print('ANSWER',a); break
else:
    print('no sha; raw',bytes(msg))
