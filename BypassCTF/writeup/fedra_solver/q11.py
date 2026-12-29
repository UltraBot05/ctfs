import json,itertools,zlib,collections,hashlib,glob,struct
j=json.load(open('p6/1_chronology.json'));P=j['precedence']
blocks=[]
for g in sorted(j['groups'],key=lambda g:g['slot_sum']):
    start=(g['slot_sum']-6)//4;rank={m:i+1 for i,m in enumerate(sorted(g['members']))}
    blocks.append([p for p in itertools.permutations(g['members']) if sum(rank[m]*(start+i) for i,m in enumerate(p))==g['weighted'] and not any(a in p and b in p and p.index(a)>p.index(b) for a,b in P)])
print([len(b) for b in blocks])
sols=[]
for c in itertools.product(*blocks):
    o=[x for p in c for x in p];pos={x:i for i,x in enumerate(o)}
    s=','.join(o)
    if all(pos[a]<pos[b] for a,b in P) and zlib.crc32(s.encode())==j['order_crc32']: sols.append(s)
assert len(sols)==1;json.dump(sols[0],open('a11.json','w'))
card=json.load(open('p6/2_archive-card.json'));cal=json.load(open('p6/2_codec-calibration.json'))
W={w['index']:collections.Counter(w['observations']).most_common(1)[0][0] for w in cal['witnesses']}
table=[W[i] for i in range(len(W))];assert sorted(table)==cal['possible_characters']
good=collections.defaultdict(list)
for f in glob.glob('p6/2_[0-9]*.dat'):
    d=open(f,'rb').read();crc,size,par=struct.unpack('>IHB',d[:7]);r=d[7:]
    if len(r)%2 or size!=69: continue
    t=table[:];L=[];ok=True
    for c,i in zip(r[::2],r[1::2]):
        if not c or i>=len(t): ok=False;break
        for _ in range(c):
            x=t.pop(i);t.insert(0,x);L.append(x)
    if not ok or len(L)!=size: continue
    L=bytes(L);order=sorted(range(size),key=lambda k:(L[k],k))
    for row in range(size):
        k=order[row];out=bytearray()
        for _ in range(size): out.append(L[k]);k=order[k]
        out=bytes(out)
        if zlib.crc32(out)==crc: good[out[:2],par].append((crc,out,f));break
print(len(good))
n=card['parts']
def go(i,par,path):
    if i==n:
        if path[-1][0]!=card['terminal_crc32']: return
        s=b''.join(x[1] for x in path)
        msg=b''.join(x[1][3:] for x in path)
        for h in (s,msg,b''.join(x[1][3:19] for x in path)):
            if hashlib.sha256(h).hexdigest()==card['archive_sha256']: return path
        return
    for x in good[b'%02d'%i,par]:
        r=go(i+1,x[0]&255,path+[x])
        if r: return r
p=go(0,0,[])
if not p: p=go(0,0,[])
print(sorted(good)[:20], {k:len(v) for k,v in good.items()} if not p else [x[1] for x in p[:2]])
a=''.join(x[1][3:].decode() for x in p);print(a);json.dump(a,open('a12.json','w'))
