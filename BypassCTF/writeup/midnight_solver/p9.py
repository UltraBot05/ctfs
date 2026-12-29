exec(open('r.py').read())
n,R,J=cur()
o=R[0]['observations']; card=o[0]['json']; cal=o[1]['json']
table=[None]*95
for w in cal['witnesses']: table[w['index']]=collections.Counter(w['observations']).most_common(1)[0][0]
assert len(set(table))==95
C=collections.defaultdict(set)
for x in o[2:]:
    d=base64.b64decode(x['base64'])
    crc,size,parent=struct.unpack('>IHB',d[:7]); r=d[7:]
    if len(r)%2 or any(c==0 for c in r[::2]) or any(i>=95 for i in r[1::2]): continue
    T=table[:];L=bytearray()
    for c,i in zip(r[::2],r[1::2]):
        for _ in range(c):
            v=T.pop(i);T.insert(0,v);L.append(v)
        if len(L)>size: break
    if len(L)!=size: continue
    order=sorted(range(size),key=lambda i:(L[i],i))
    for p in range(size):
        q=p;out=bytearray()
        for _ in range(size): q=order[q];out.append(L[q])
        if zlib.crc32(out)==crc: C[parent].add((bytes(out),crc))
def walk(i,tag,acc,last):
    if i==card['parts']:
        if last==card['terminal_crc32'] and hashlib.sha256(acc).hexdigest()==card['archive_sha256']: yield acc
        return
    for pl,crc in C.get(tag,()):
        if pl[:3]==b'%02d|'%i: yield from walk(i+1,crc&255,acc+pl[3:],crc)
a1=next(walk(0,0,b'',0)).decode()
obs={x['name']:x['json'] for x in R[1]['observations']}
cap=obs['captures.json']; ch=obs['channel-calibration.json']
rec={r['channel']:r['captured'] for r in cap['records']}
res={}
for c in ch['channels']:
    p=c['modulus'];V=c['test_vectors']
    best=collections.Counter()
    for i in range(len(V)):
        for j in range(i):
            (x1,y1),(x2,y2)=V[i],V[j]
            if (x1-x2)%p:
                g=(y1-y2)*pow(x1-x2,-1,p)%p; best[(g,(y1-g*x1)%p)]+=1
    g,b=best.most_common(1)[0][0]; assert sum((g*x+b-y)%p==0 for x,y in V)>=len(V)-2
    res[c['channel']]=((rec[c['channel']]-b)*pow(g,-1,p)%p,p)
ids=sorted(res); print(len(ids))
def crt(L):
    x,M=0,1
    for r,p in L:
        x+=M*((r-x)*pow(M,-1,p)%p);M*=p
    return x,M
for bad in itertools.combinations(ids,cap['faults']):
    good=[res[i] for i in ids if i not in bad]
    x,M=crt(good)
    if x<2**150 and hashlib.sha256(x.to_bytes(19,'big')).hexdigest()==cap['sha256']:
        a2=f"{x}|{','.join(bad)}";break
save(a1,a2)
