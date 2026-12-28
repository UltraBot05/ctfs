import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
a,b=load(5); j=obs(a); X=j['probes']; W=j['width']; fn=[]
def fit(i,pq):
    B={}; k=i+1
    for x,y in X:
        v=(x&(1<<i)-1)<<1|1; z=(y>>i^x>>i)&1
        if pq: z^=(x>>pq[0]&x>>pq[1])&1
        v|=z<<k
        while v&(1<<k)-1:
            p=(v&(1<<k)-1).bit_length()-1
            if p in B: v^=B[p]
            else: B[p]=v; break
        else:
            if v: return None
    s=0
    for p in sorted(B):
        v=B[p]; s|=(((v>>k)^(bin(v&s&((1<<p)-1)).count('1')))&1)<<p
    return s,len(B)==k
for i in range(W):
    c=[(pq,r) for pq in (itertools.combinations(range(i),2) if i>=2 else [None]) if (r:=fit(i,pq))]; assert len(c)==1 and c[0][1][1],(i,c); fn.append((c[0][0],c[0][1][0]))
o=b''
for y in j['target']:
    x=0
    for i,(pq,s) in enumerate(fn):
        z=(y>>i)&1; z^=bin(s&(x<<1|1)).count('1')&1
        if pq: z^=(x>>pq[0]&x>>pq[1])&1
        x|=z<<i
    o+=x.to_bytes(3,'little')
A1=o.rstrip(b'\0').decode(); print(A1)
Fx=obs(b,0)['fixtures']; T=obs(b,1); N=T['registers']; prog=base64.b64decode(b['observations'][2]['base64']); term=bytes.fromhex(obs(b,3)['exported'])
pk=[max((collections.Counter(bytes.fromhex(f['packed'])[s]^f['logical'][g] for f in Fx).most_common(1)[0][::-1][::-1][1],g,collections.Counter(bytes.fromhex(f['packed'])[s]^f['logical'][g] for f in Fx).most_common(1)[0][0]) for g in range(3)) for s in range(3)]; print(pk)
def unp(d):
    r=[]
    for i in range(0,len(d),3):
        f=[0]*3
        for s,(_,g,m) in enumerate(pk): f[g]=d[i+s]^m
        r.append(f)
    return r
TR=[(bytes.fromhex(t['before']),unp(bytes.fromhex(t['packed_stream'])),bytes.fromhex(t['exported_after'])) for t in T['traces']]
ex=[max(range(N),key=lambda i:sum(u[i]==w[e] for u,_,w in TR)) for e in range(N)]; print(ex); assert len(set(ex))==N
prog=unp(prog); opc=sorted({q[0] for q in prog}|{q[0] for t in TR for q in t[1]}); print(opc,len(prog)); assert len(opc)==7
NM=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
def ap(s,o,a,b,inv=0):
    if o=='XOR':s[a]^=b
    elif o=='ADD':s[a]=s[a]+(-b if inv else b)&255
    elif o=='ROL':k=(-b if inv else b)%8;s[a]=(s[a]<<k|s[a]>>(8-k))&255
    elif o=='SWAP':s[a],s[b]=s[b],s[a]
    elif o=='MIX':s[a]=s[a]+(-s[b] if inv else s[b])&255
    elif o=='MUL':s[a]=s[a]*(pow(b|1,-1,256) if inv else b|1)&255
    else:s[a]^=s[b]
res=[]
for q in itertools.permutations(NM):
    m=dict(zip(opc,q)); v=0
    for u,I,w in TR:
        s=list(u)
        try:
            for o,x,y in I: ap(s,m[o],x,y)
        except IndexError: v=9**9;break
        v+=sum(s[ex[e]]!=w[e] for e in range(N))
        if v>400: break
    res.append((v,q))
res.sort(); print(res[:3]); m=dict(zip(opc,res[0][1])); s=[0]*N
for e in range(N): s[ex[e]]=term[e]
for o,x,y in reversed(prog): ap(s,m[o],x,y,1)
J=lambda v:','.join(map(str,v)); print(bytes(s))
finish(5,[A1,f"{bytes(s).hex()}|{J(g for _,g,_ in pk)}|{J(q for _,_,q in pk)}|{J(ex)}|{','.join(f'{o}:{m[o]}' for o in opc)}"])
