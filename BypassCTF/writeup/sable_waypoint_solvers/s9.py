from drv import *
import collections,zlib as Z
a,b=load(9);b=b['observations.json'];T=a['compound-traces.json'];R=a['recording.json']
Q=T['states'];A=T['input_symbols'];O={}
for t in T['traces']:
    k=(t['start'],t['inputs'][0]);assert O.setdefault(k,t['outputs'][0])==t['outputs'][0]
print(len(O))
D={k:set(Q) for k in O}
ch=True
while ch:
    ch=False
    for t in T['traces']:
        I=t['inputs'];n=len(I);f=[{t['start']}]
        for i in range(n):
            f.append({y for x in f[-1] for y in D[x,I[i]] if (i+1==n and y==t['end']) or (i+1<n and (i==0 or O[y,I[i+1]]==t['outputs'][i+1]))})
        for i in range(n-1,-1,-1):f[i]={x for x in f[i] if D[x,I[i]]&f[i+1]}
        assert f[0]
        for i in range(n):
            if len(f[i])==1:
                x=next(iter(f[i]));z=D[x,I[i]]&f[i+1]
                if z!=D[x,I[i]]:D[x,I[i]]=z;ch=True
print(collections.Counter(map(len,D.values())))
V=collections.defaultdict(collections.Counter)
for t in T['traces']:
    if len(t['inputs'])>1:
        k=(t['start'],t['inputs'][0])
        for y in D[k]:V[k][y]+=O[y,t['inputs'][1]]==t['outputs'][1]
N={}
for k in D:
    c=V[k].most_common(2) or [(next(iter(D[k])),0)]
    if len(D[k])>1:print(k,D[k],c)
    N[k]=c[0][0]
s=R['initial'];S={s:''}
for o in R['encoded']:
    S={N[x,i]:m+i for x,m in S.items() for i in A if O[x,i]==o}
m=S[R['terminal']];print(Z.crc32(m.encode())==R['crc32'],S.keys())
tb='\n'.join(f'{q},{i},{O[q,i]},{N[q,i]}' for q in Q for i in A)
A1=m+'|'+hashlib.sha256(tb.encode()).hexdigest()
P=set(map(tuple,b['plate']));best=(0,)
for w in range(8):
  for sc in range(2,6):
    g=lambda x,y:tuple(sc*v for v in ((x if w&1 else -x),(y if w&2 else -y))[::1 if w&4 else -1])
    B=[(l,g(x,y)) for l,x,y in b['base']]
    (d,c),=collections.Counter((p[0]-u[0],p[1]-u[1]) for _,u in B for p in P).most_common(1)
    if c>best[0]:best=(c,sorted(l for l,u in B if (u[0]+d[0],u[1]+d[1]) in P))
print(best[0])
go(9,[A1,','.join(best[1])])
