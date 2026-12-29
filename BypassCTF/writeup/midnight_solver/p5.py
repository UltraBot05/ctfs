exec(open('r.py').read())
n,R,J=cur()
o={x['name']:x['json'] for x in R[0]['observations']}; h=o['headers.json']
off={m:collections.Counter(c['trusted']-c['raw'] for c in h['clock_calibration'] if c['medium']==m).most_common(1)[0][0] for m in ('amber','obsidian')}
F={}
for m in off:
    F[m]=collections.defaultdict(set)
    for f in o[m+'.json']['fragments']: F[m][f['raw_time']+off[m]].add(f['fragment'])
V={}
for x in h['headers']:
    near=lambda m:{f for d in range(-2,3) for f in F[m].get(x['time']+d,())}
    for a in near('amber'):
        for b in near('obsidian'):
            if hashlib.sha256(f"{x['id']}|{x['sequence']}|{x['time']}|{a+b}|{x['parent']}".encode()).hexdigest()==x['digest']: V[x['digest']]=(x,a+b)
ch=[];d=h['terminal']
while d!=h['genesis']:
    x,p=V[d];ch.append((x,p));d=x['parent']
ch.reverse(); assert [x['sequence'] for x,_ in ch]==list(range(42)); print(off,len(V))
a1=','.join(x['id'] for x,_ in ch)+'|'+hashlib.sha256(''.join(p for _,p in ch).encode()).hexdigest()
s=J[1];p=s['p'];X=dict(s['lane_calibration']);G=collections.defaultdict(list)
# packet = [stripe, lane, value]
for st,l,v in s['packets']: G[st].append((X[l],v))
out=b''
for st in sorted(G):
    c=solve_lin([[pow(x,j,p) for j in range(6)]+[v] for x,v in G[st]],p); out+=bytes(c)
print(len(G),hashlib.sha256(out).hexdigest()==s['answer_sha256'],repr(out))
if hashlib.sha256(out).hexdigest()!=s['answer_sha256']: out=out.rstrip(b'\0'); print(hashlib.sha256(out).hexdigest()==s['answer_sha256'])
save(a1,out.decode())
