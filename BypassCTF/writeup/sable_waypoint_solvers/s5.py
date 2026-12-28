from drv import *
from modp import solve
import base64,itertools,zlib as Z,collections
a,b=load(5);L=a['compound-lexicon.json'];T=a['long-inscription.json']
dom={s:None for s in L['symbols']}
def splits(e):
    n=len(e)
    for i in (2,3,4):
        for j in (2,3,4):
            if 2<=n-i-j<=4:yield e[:i],e[i:i+j],e[i+j:]
def prop(dom):
    ch=True
    while ch:
        ch=False
        for x in L['examples']:
            g=x['gloss'];S=[t for t in splits(x['encoded']) if all(dom[k] is None or c in dom[k] for k,c in zip(g,t)) and all(t[i]==t[j] for i in range(3) for j in range(i) if g[i]==g[j])]
            for i,k in enumerate(g):
                n={t[i] for t in S}
                if dom[k] is None or not dom[k]<=n:dom[k]=n if dom[k] is None else dom[k]&n;ch=True
                if not dom[k]:return None
        for k,v in dom.items():
            if v and len(v)==1:
                q=next(iter(v))
                for m,w in dom.items():
                    if m!=k and w:
                        n={z for z in w if not z.startswith(q) and not q.startswith(z)}
                        if n!=w:dom[m]=n;ch=True
                        if not n:return None
    return dom
sol=[]
def rec(d):
    d=prop(dict(d))
    if d is None:return
    o=[k for k in d if len(d[k])>1]
    if not o:
        D={next(iter(v)):k for k,v in d.items()};m='';i=0;e=T['encoded']
        while i<len(e):
            for n in (2,3,4):
                if e[i:i+n] in D:m+=D[e[i:i+n]];i+=n;break
            else:return
        if len(m)==T['symbol_count'] and Z.crc32(m.encode())==T['crc32']:sol.append((m,{v:k for k,v in D.items()}))
        return
    k=min(o,key=lambda k:len(d[k]))
    for v in d[k]:rec({**d,k:{v}})
rec(dom);print(len(sol));m,D=sol[0]
A1=m+'|'+','.join(D[s] for s in L['symbols'])
G=collections.defaultdict(list);p=257
for n,o in b.items():
    if n.startswith('shards/'):
        r=base64.b64decode(o['base64']);G[r[:10]].append((n[7:-4],r[10],[int.from_bytes(r[11+2*i:13+2*i],'big') for i in range(20)]))
bad=[];fr={}
for g,S in G.items():
    ok=0
    for ex in itertools.combinations(range(len(S)),2):
        K=[s for i,s in enumerate(S) if i not in ex]
        c=[]
        for col in range(20):
            M=[[pow(x,k,p) for k in range(8)]+[y[col]] for _,x,y in K]
            v=solve(M[:8],p)
            if v is None or any(sum(q*w for q,w in zip(v,r))%p!=r[-1] for r in M[8:]):break
            c.append(v)
        else:
            ok+=1;bad+=[S[i][0] for i in ex];f=bytes(c[j][k]%256 for k in range(8) for j in range(20))
            print(g,len(S),f)
            n=f[1];assert int.from_bytes(f[2+n:6+n],'big')==Z.crc32(f[:2+n]);fr[f[0]]=f[2:2+n].decode()
    assert ok==1
go(5,[A1,''.join(fr[k] for k in sorted(fr))+'|'+','.join(sorted(bad))])
