exec(open('r.py').read())
n,R,J=cur()
o=R[0]['observations']; k=o[0]['json']
S=collections.defaultdict(dict)
for x in o[1:]:
    d=base64.b64decode(x['base64'])
    if zlib.crc32(d[:-4])==int.from_bytes(d[-4:],'big'): S[int.from_bytes(d[:2],'big')][d[2]]=d[3:-4]
out=b''
for s in sorted(S):
    L=S[s]; miss=[i for i in range(7) if i not in L]; assert len(miss)==1
    if miss[0]<6:
        L[miss[0]]=bytes(np.bitwise_xor.reduce([np.frombuffer(v,np.uint8) for v in L.values()]))
    out+=b''.join(L[i] for i in range(6))
out=out[:k['size']]; print(len(S),hashlib.sha256(out).hexdigest()==k['archive_sha256']); a1=out[256:304].decode()
o=R[1]['observations']; k=o[0]['json']
C=collections.defaultdict(set)
for x in o[1:]:
    d=base64.b64decode(x['base64'])
    for rev in 'AB':
        if rev=='A': tag,ordn,ln,crc=struct.unpack('<BBHI',d[:8])
        else: crc,ordn,tag,ln=struct.unpack('>IBBH',d[:8])
        b=d[8:]
        if ln!=len(b) or len(b)%2: continue
        b=bytes(c^((tag^(ordn*29))&255) for c in b)
        pairs=[(b[i],b[i+1]) if rev=='A' else (b[i+1],b[i]) for i in range(0,len(b),2)]
        if any(c==0 for c,v in pairs): continue
        last=0;pl=bytearray()
        for c,v in pairs:
            for _ in range(c): last^=v; pl.append(last)
        if zlib.crc32(pl)==crc: C[(ordn,tag)].add((bytes(pl),crc))
def walk(i,tag,acc,last):
    if i==k['blocks']:
        if last==k['terminal_crc32'] and hashlib.sha256(acc).hexdigest()==k['archive_sha256']: yield acc
        return
    for pl,crc in C.get((i%8,tag),()): yield from walk(i+1,crc&255,acc+pl,crc)
a2=next(walk(0,0,b'',0))
save(a1,a2.decode())
