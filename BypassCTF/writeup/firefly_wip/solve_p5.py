import struct, json, base64, hashlib
from collections import Counter
raw=open('rec3.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
lp=recs[0]
card=lp['observations'][0]['json']
lanes=[base64.b64decode(o['base64']) for o in lp['observations'][1:]]  # lanes/0..7
W=card['width']; size=card['size']; calib=card['calibration']
cal=[(bytes.fromhex(a),bytes.fromhex(b)) for a,b in calib]
# infer perm[c], mask[c]: emitted col c = original[perm[c]] ^ mask[c]
perm=[None]*W; mask=[None]*W
for c in range(W):
    best=(-1,None,None)
    for p in range(W):
        cnt=Counter(e[c]^o[p] for o,e in cal)
        m,k=cnt.most_common(1)[0]
        if k>best[0]: best=(k,p,m)
    perm[c]=best[1]; mask[c]=best[2]
    print('col',c,'<-orig',perm[c],'mask',mask[c],'consensus',best[0],'/',len(cal))
assert sorted(perm)==list(range(W)),'perm not bijection: '+str(perm)
nwords=len(lanes[0])
out=bytearray()
for k in range(nwords):
    word=[0]*W
    for c in range(W):
        word[perm[c]] = lanes[c][k]^mask[c]
    out+=bytes(word)
stream=bytes(out)[:size]  # discard terminal zero padding after size
print('stream len',len(stream),'sha',hashlib.sha256(stream).hexdigest())
print('expect',card['archive_sha256'],'MATCH',hashlib.sha256(stream).hexdigest()==card['archive_sha256'])
ans=stream[256:256+48].decode('ascii')
print('ANSWER:',ans); open('ans5.txt','w').write(ans)
