import sqlite3,collections,binascii,hashlib,zlib,json
c=sqlite3.connect('file:v2.sqlite?mode=ro',uri=True)
cfg=json.loads(dict(c.execute('select key,value from configuration'))['volume'])
M=cfg['modulus'];LEN=cfg['length'];PB=cfg['page_bytes'];TARGET=cfg['volume_sha256']
a_,b_=12588,26115;ainv=pow(a_,M-2,M)
pm={p:e for p,e in c.execute('select physical,expected from page_map')}
rows=collections.defaultdict(list)
for phys,rev,parent,result,payload,crc in c.execute('select physical,revision,parent,result,payload,crc from journal'):
    if (binascii.crc32(payload)&0xffffffff)==(crc&0xffffffff):
        rows[phys].append((rev,bytes(parent),bytes(result),bytes(payload)))
Z=b'\x00'*12
def dig(p):return hashlib.sha256(p).digest()[:12]
pages={}
for phys,rs in rows.items():
    known={}
    for rev,parent,result,payload in rs:
        if rev==0 and parent==Z:
            known[dig(payload)]=payload
    changed=True
    while changed:
        changed=False
        for rev,parent,result,payload in rs:
            if parent in known and result not in known:
                np=bytes(x^y for x,y in zip(known[parent],payload))
                known[result]=np;changed=True
    exp=pm.get(phys)
    sel=next((p for d,p in known.items() if d==exp),None)
    if sel is None:
        sel=next((p for p in known.values() if dig(p)==exp),None)
    pages[phys]=sel
miss=[p for p,v in pages.items() if v is None]
print('pages',len(pages),'resolved',sum(1 for v in pages.values() if v),'miss',miss[:5])
order=sorted((p for p in pages if pages[p]),key=lambda p:((p-b_)*ainv)%M)
blob=b''.join(pages[p] for p in order)[:LEN]
out=zlib.decompress(blob)
print('inflated',len(out),'sha ok',hashlib.sha256(out).hexdigest()==TARGET,out[:16])
open('v3.sqlite','wb').write(out)
