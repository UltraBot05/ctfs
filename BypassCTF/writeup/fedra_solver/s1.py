import sys,struct,json,zlib,hashlib,collections
d=open(sys.argv[1],'rb').read()
jl,n=struct.unpack('<II',d[8:16]); m=json.loads(d[16:16+jl]); off=16+jl
print(jl,n,len(d)-off,n*1040)
X=m['calibration'][0][1]
bit=[None]*16
for l,p in m['calibration']:
    if l and l&(l-1)==0: bit[l.bit_length()-1]=(p^X)
def ph(l):
    r=X
    for i in range(16):
        if l>>i&1: r^=bit[i]
    return r
assert all(ph(l)==p for l,p in m['calibration'])
recs=collections.defaultdict(list); bad=0
for i in range(n):
    r=d[off+i*1040:off+(i+1)*1040]
    magic,tag,gen,kind,_,sz=struct.unpack('<4sHHBBH',r[:12])
    if magic!=b'BSEC' or zlib.crc32(r[:-4])!=struct.unpack('<I',r[-4:])[0]: bad+=1;continue
    recs[tag,gen].append((kind,sz,r[12:1036]))
print('bad',bad)
def get(l,g,h=None,kind=None):
    c={b for k,s,b in recs.get((ph(l),g),[]) if (kind is None or k==kind) and (h is None or hashlib.sha256(b).hexdigest()==h)}
    assert len(c)==1,(l,g,kind,len(c)); return c.pop()
def js(b): return json.loads(b.rstrip(b'\0'))
l,g,h=m['root'][0]; root=js(get(l,g,h))
print(str(root)[:500])
def walk(refs,kind): return [js(get(l,g,h,kind)) for l,g,h in refs]
k5=[root] 
print(type(root), recs[ph(l),g][0][0])
json.dump(root,open('root.json','w'))
k3=[]
for c4 in walk(root,4):
    k3+=walk(c4,3)
ex=[e for leaf in k3 for e in leaf]
print(len(ex), str(ex[:2])[:600])
ex.sort(key=lambda e:e['extent']); assert [e['extent'] for e in ex]==list(range(205))
out=b''
for e in ex:
    def lane(l,k):
        c={b for kk,s,b in recs.get((ph(l),e['generation']),[]) if kk==k}
        assert len(c)<=1; return c.pop() if c else None
    ls=[lane(l,1) for l in e['lanes']]
    miss=[i for i,x in enumerate(ls) if x is None]; assert len(miss)==1
    p=lane(e['parity'],2)
    v=int.from_bytes(p,'big')
    for x in ls:
        if x is not None: v^=int.from_bytes(x,'big')
    ls[miss[0]]=v.to_bytes(1024,'big')
    assert hashlib.sha256(b''.join(ls)).hexdigest()==e['digest']
    out+=b''.join(ls)
c=out[:m['compressed_length']]
a=zlib.decompress(c)
print('sha comp',hashlib.sha256(c).hexdigest()==m['archive_sha256'],'plain',hashlib.sha256(a).hexdigest()==m['archive_sha256'],len(a))
open('archive.bin','wb').write(a)
print(a[:6],a[6:38].hex())
