import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
a,b=load(13); j=obs(a); F=collections.defaultdict(collections.Counter);G=collections.defaultdict(collections.Counter)
for x,y in j['probes']: F[x&15][x>>4^y>>4]+=1; G[y>>4][(x^y)&15]+=1
print(len(F),len(G),max(len(v) for v in [*F.values(),*G.values()])); F={k:v.most_common(1)[0][0] for k,v in F.items()};G={k:v.most_common(1)[0][0] for k,v in G.items()}
o=[]
for y in j['target']: L=y>>4;R=(y&15)^G[L]; o.append((L^F[R])<<4|R)
A1=bytes(o).rstrip(b'\0').decode()
j=obs(b); C=j['costs'];n=len(C);N=[[] for _ in C]
for u,v in j['edges']: N[u].append(v);N[v].append(u)
lb=[0]*(n+1)
for i in range(n-1,-1,-1): lb[i]=lb[i+1]+min(C[i])
best=(10**9,()); col=[-1]*n
def go(i,c):
    global best
    if c+lb[i]>best[0]: return
    if i==n: best=min(best,(c,tuple(col))); return
    for k in range(4):
        if all(col[u]!=k for u in N[i] if u<i): col[i]=k; go(i+1,c+C[i][k]); col[i]=-1
go(0,0); print(best)
finish(13,[A1,f"{best[0]}|{''.join(map(str,best[1]))}"])
