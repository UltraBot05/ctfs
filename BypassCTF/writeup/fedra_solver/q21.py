import json,zlib,struct,hashlib,itertools,collections
j=json.load(open('p11/1_observations.json'));F=collections.defaultdict(lambda:collections.defaultdict(set));cnt={}
for h in j['pages']:
    d=bytes.fromhex(h)
    if zlib.crc32(d[:-4])!=struct.unpack('<I',d[-4:])[0]: continue
    fid,i,n=struct.unpack('<IBB',d[:6]);F[fid,n][i].add(d[6:-4])
R={}
for (fid,n),v in F.items():
    if len(v)!=n: continue
    for c in itertools.product(*(v[i] for i in range(n))):
        f=b''.join(c)
        if len(f)>=38 and zlib.crc32(f[:-4])==struct.unpack('<I',f[-4:])[0] and hashlib.blake2s(f[:-16],digest_size=12).digest()==f[-16:-4]:
            R[f[-16:-4].hex()]=(struct.unpack('<H',f[:2])[0],f[2:14].hex(),f[14:22])
d=j['terminal'];out=[]
while d!='0'*24:
    s,d,p=R[d];out.append(p)
a=b''.join(out[::-1]).decode();print(len(out),a,hashlib.sha256(a.encode()).hexdigest()==j['answer_sha256']);json.dump(a,open('a21.json','w'))
s=json.load(open('p11/2_seating.json'));N=s['names'];C=s['constraints']
ok={'distance':lambda x,y,v:abs(x-y)==v,'before':lambda x,y,v:x<y,'parity':lambda x,y,v:abs(x-y)%2==v,'gap':lambda x,y,v:abs(x-y)>=v}
sols=[]
for p in itertools.permutations(range(10)):
    pos=dict(zip(N,p))
    if all(ok[c['kind']](pos[c['a']],pos[c['b']],c['value']) for c in C): sols.append(','.join(sorted(N,key=pos.get)))
print(len(sols),sols[:3]);json.dump(sols[0],open('a22.json','w'))
