exec(open('r.py').read())
n,R,J=cur()
a,b=J
T,E,obs,S=a['transition_cost'],a['emission_cost'],a['observations'],a['states']
K=len(S);N=len(obs)
# suffix cost V[t][i]: min cost of observations t.. given previous state i
V=[[0 if i==a['terminal'] else 10**12 for i in range(K)]]
for o in reversed(obs):
    V.append([min(T[i][j]+E[j][o]+V[-1][j] for j in range(K)) for i in range(K)])
V.reverse()
s=a['start'];path=''
for t,o in enumerate(obs):
    s=next(j for j in range(K) if T[s][j]+E[j][o]+V[t+1][j]==V[t][s]); path+=S[s]
a1=f"{V[0][a['start']]}|{path}"
G=collections.defaultdict(list)
for seq,key,prev,st,crc in b['rows']: G[seq].append((key,prev,st,crc))
out=b''
for seq in sorted(G):
    rows=G[seq]
    print_=None
    def dec(key,prev,st):
        r=[]
        for c in st: v=c^prev^key; r.append(v); prev=v
        return bytes(r)
    heads=collections.Counter((k,p,c) for k,p,_,c in rows)
    found=set()
    for (key,prev,crc) in heads:
        cols=[sorted({r[2][i] for r in rows}) for i in range(8)]
        for st in itertools.product(*cols):
            d=dec(key,prev,st)
            if zlib.crc32(d)==crc: found.add(d)
    assert len(found)==1,(seq,found,heads)
    out+=found.pop()
a2=out.decode()
print(hashlib.sha256(out).hexdigest()==b['answer_sha256'])
save(a1,a2)
