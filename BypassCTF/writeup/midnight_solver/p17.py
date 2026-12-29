exec(open('r.py').read())
n,R,J=cur()
o,q=J
G=sorted(o['groups'],key=lambda g:g['slot_sum']); print([g['slot_sum'] for g in G])
pre=o['precedence']; opts=[]
for gi,g in enumerate(G):
    mem=g['members']; base=4*gi; assert g['slot_sum']==4*base+6
    rank={m:i+1 for i,m in enumerate(sorted(mem))}
    opts.append([p for p in itertools.permutations(mem) if sum(rank[m]*(base+i) for i,m in enumerate(p))==g['weighted']
                 and not any(a in p and b in p and p.index(a)>p.index(b) for a,b in pre)])
print([len(x) for x in opts])
sols=[]
for c in itertools.product(*opts):
    order=[e for p in c for e in p]; s=','.join(order)
    if zlib.crc32(s.encode())==o['order_crc32']:
        pos={e:i for i,e in enumerate(order)}
        if all(pos[a]<pos[b] for a,b in pre): sols.append(s)
assert len(sols)==1; a1=sols[0]
m=251; probes=q['probes']
res=None
for per in range(5,11):
    for a in range(251):
        ks=[];bad=0
        for r in range(per):
            cnt=collections.Counter((c[i]-M[i]-a*c[i-1])%m for M,c in probes for i in range(1,len(c)) if i%per==r)
            v,h=cnt.most_common(1)[0]; ks.append(v); bad+=sum(cnt.values())-h
        if bad<=2: print(per,a,ks,bad); res=(per,a,ks)
    if res: break
per,a,ks=res
iv=collections.Counter((c[0]-M[0]-ks[0])*pow(a,-1,m)%m for M,c in probes).most_common(1)[0][0]
T=q['target'];prev=iv;out=bytearray()
for i,c in enumerate(T): out.append((c-ks[i%per]-a*prev)%m); prev=c
print(hashlib.sha256(out).hexdigest()==q['answer_sha256'],out)
save(a1,out.decode())
