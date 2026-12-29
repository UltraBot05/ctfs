import json,collections,hashlib,struct
c=json.load(open('p7/1_card.json'));T=[]
for o in range(8):
    T.append(max((sum(((e>>o)&1)==((s>>k)&1)^p for s,e in c['samples']),k,p) for k in range(8) for p in (0,1)))
print(T)
out=[0]*c['size']
for i in range(8):
    d=open(f'p7/1_{i}.rle','rb').read();bits=[]
    for b,n in struct.iter_unpack('<BI',d): bits+=[b]*n
    assert len(bits)==c['size'],len(bits)
    _,k,p=T[i]
    for x,b in enumerate(bits): out[x]|=(b^p)<<k
out=bytes(out);print(hashlib.sha256(out).hexdigest()==c['archive_sha256'],out[256:304])
json.dump(out[256:304].decode(),open('a13.json','w'))
o=json.load(open('p7/2_observations.json'));M=[]
for j in range(7):
    M.append(max((collections.Counter(e[j]^s[i] for s,e in o['probes']).most_common(1)[0][::-1],i) for i in range(7)))
print(M)
res=b''
for row in o['target']:
    r=[None]*7
    for j,((n,m),i) in enumerate(M):
        if row[j] is not None: r[i]=row[j]^m
    miss=r.index(None);assert r.count(None)==1
    x=0
    for v in r:
        if v is not None:x^=v
    r[miss]=x;res+=bytes(r[:6])
a=res.decode();print(a,hashlib.sha256(res).hexdigest()==o['answer_sha256']);json.dump(a,open('a14.json','w'))
