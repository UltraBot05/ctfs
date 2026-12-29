import json,glob,struct,zlib,hashlib,collections
card=json.load(open('p2/2_directory-card.json'));n=card['blocks']
cands=[]
for f in glob.glob('p2/2_[0-9]*.bin'):
    d=open(f,'rb').read()
    for rev in 'AB':
        if rev=='A': par,o,ln,crc=struct.unpack('<BBHI',d[:8])
        else: crc,o,par,ln=struct.unpack('>IBBH',d[:8])
        if ln!=len(d)-8 or ln%2: continue
        k=(par^(o*29))&255;p=bytes(x^k for x in d[8:]);out=bytearray()
        ok=True
        for i in range(0,ln,2):
            c,v=(p[i],p[i+1]) if rev=='A' else (p[i+1],p[i])
            if not c: ok=False
            out+=bytes([v])*c
        prev=0;dec=bytearray()
        for x in out: prev^=x;dec.append(prev)
        if ok and zlib.crc32(dec)==crc: cands.append((o,par,crc,bytes(dec),f))
print(len(cands))
by=collections.defaultdict(list)
for c in cands: by[c[0],c[1]].append(c)
def go(i,par,path):
    if i==n:
        if path[-1][2]==card['terminal_crc32']:
            s=b''.join(x[3] for x in path)
            if hashlib.sha256(s).hexdigest()==card['archive_sha256']: return s
        return
    for c in by[i%8,par]:
        r=go(i+1,c[2]&255,path+[c])
        if r: return r
s=go(0,0,[])
print(s[:200]);json.dump(s.decode(),open('a4.json','w'))
