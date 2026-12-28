import struct, json, zlib
raw=open('rec8.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
up=recs[0]['observations'][0]['json']
W=up['width']; N=W*W; known={int(k):v for k,v in up['known'].items()}; par=up['parities']; CK=up['checksum']
unk=[i for i in range(N) if i not in known]
col={c:j for j,c in enumerate(unk)}  # unknown cell -> var index
nv=len(unk)
# build rows as bitmask over nv vars + rhs
rows=[]
for p in par:
    mask=0; rhs=p['parity']
    for c in p['cells']:
        if c in known: rhs^=known[c]
        else: mask|=(1<<col[c])
    rows.append((mask,rhs))
# gaussian elim GF(2)
piv={}
for mask,rhs in rows:
    m,r=mask,rhs
    while m:
        lb=m & -m; b=lb.bit_length()-1
        if b in piv:
            pm,pr=piv[b]; m^=pm; r^=pr
        else:
            piv[b]=(m,r); break
sol=[0]*nv
for b in sorted(piv,reverse=True):
    m,r=piv[b]; v=r
    mm=m & ~(1<<b)
    while mm:
        lb=mm&-mm; bb=lb.bit_length()-1; v^=sol[bb]; mm^=lb
    sol[b]=v
img=[0]*N
for c,v in known.items(): img[c]=v
for c,j in col.items(): img[c]=sol[j]
s=''.join(map(str,img))
print('len',len(s),'crc ok',(zlib.crc32(s.encode())&0xffffffff)==CK)
assert (zlib.crc32(s.encode())&0xffffffff)==CK
open('ans15.txt','w').write(s); print('ANSWER',s)
