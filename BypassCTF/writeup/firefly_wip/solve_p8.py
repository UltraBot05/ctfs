import struct, json, base64, zlib, hashlib
raw=open('rec4.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
ae=recs[1]
card=ae['observations'][0]['json']
frags=[base64.b64decode(o['base64']) for o in ae['observations'][1:]]
NB=card['blocks']; TERM=card['terminal_crc32']; ASHA=card['archive_sha256']
print('nfrags',len(frags),'blocks',NB,'term',TERM)

def expand_and_decode(dw, rev):
    # pairs: A->(count,value), B->(value,count)
    if len(dw)%2!=0: return None
    out=bytearray()
    for k in range(0,len(dw),2):
        a,b=dw[k],dw[k+1]
        if rev=='A': count,val=a,b
        else: val,count=a,b
        if count==0: return None
        out+=bytes([val])*count
    # undo xor-delta
    pt=bytearray(); prev=0
    for db in out:
        p=db^prev; pt.append(p); prev=p
    return bytes(pt)

cands=[]  # (parent_tag, ordinal, crc32, plaintext, fragidx, rev)
for fi,fr in enumerate(frags):
    if len(fr)<8: continue
    for rev in ('A','B'):
        if rev=='A':
            parent,ordv,plen=fr[0],fr[1],struct.unpack('<H',fr[2:4])[0]; crc=struct.unpack('<I',fr[4:8])[0]
        else:
            crc=struct.unpack('>I',fr[0:4])[0]; ordv=fr[4]; parent=fr[5]; plen=struct.unpack('>H',fr[6:8])[0]
        payload=fr[8:8+plen]
        if len(payload)!=plen: continue
        wb=(parent^(ordv*29))&255
        dw=bytes(b^wb for b in payload)
        pt=expand_and_decode(dw,rev)
        if pt is None: continue
        if (zlib.crc32(pt)&0xffffffff)==crc:
            cands.append((parent,ordv,crc,pt,fi,rev))
print('valid candidates',len(cands))
# index by (parent, ordinal)
from collections import defaultdict
bykey=defaultdict(list)
for c in cands: bykey[(c[0],c[1])].append(c)
# DFS chain: block0 parent=0 ord=0; block i parent=prevcrc&0xff ord=i%8; 29 blocks; last crc==TERM; sha matches
def dfs(pos, parent, used, chain):
    if pos==NB:
        if chain[-1][2]==TERM:
            data=b''.join(c[3] for c in chain)
            if hashlib.sha256(data).hexdigest()==ASHA: return chain
        return None
    for c in bykey.get((parent,pos%8),[]):
        if c[4] in used: continue
        res=dfs(pos+1, c[2]&0xff, used|{c[4]}, chain+[c])
        if res: return res
    return None
chain=dfs(0,0,set(),[])
assert chain, 'no chain found'
data=b''.join(c[3] for c in chain)
print('chain len',len(chain),'last crc',chain[-1][2],'sha ok',hashlib.sha256(data).hexdigest()==ASHA)
print('archive bytes',len(data))
print('as text:',repr(data[:120]))
# Canonical answer: all genuine plaintext blocks concatenated in order
try:
    ans=data.decode('ascii'); print('ANSWER(ascii):',ans[:200])
except:
    ans=data.decode('latin1'); print('not pure ascii, latin1 used')
open('ans8.bin','wb').write(data)
open('ans8.txt','w',encoding='latin1').write(ans)
