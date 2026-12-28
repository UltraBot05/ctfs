from a0 import *
from itertools import permutations,product
from collections import Counter
d=json.load(open('w9.json',encoding='utf-8'))['cases'];O=d[0]['observations']
Lr,Rj=O[0]['json']['records'],O[1]['json'];Rr,Cal=Rj['records'],Rj['calibration']
best=None
for p in permutations(range(5)):
    for s in product((1,-1),repeat=5):
        offs=[Counter(r[j]-s[j]*l[p[j]] for l,r in Cal).most_common(1)[0] for j in range(5)]
        sc=min(c for _,c in offs)
        if best is None or sc>best[0]:best=(sc,p,s,[o for o,_ in offs])
print(best);_,p,s,off=best
T=lambda l:[s[j]*l[p[j]]+off[j] for j in range(5)]
pairs=[]
for l in Lr:
    m=[r['id'] for r in Rr if sum(a==b for a,b in zip(T(l['signature']),r['signature']))>=4]
    assert len(m)==1,m;pairs.append(f"{l['id']}:{m[0]}")
a1=','.join(sorted(pairs))
g=d[1]['observations'][0]['json'];C=g['costs'];n=len(C);adj=[set() for _ in C]
for a,b in g['edges']:adj[a].add(b);adj[b].add(a)
mn=[min(c) for c in C];suf=[sum(mn[i:]) for i in range(n+1)]
B=[10**9,None]
def rec(i,col,c,strict):
    if c+suf[i]>B[0] or (strict and c+suf[i]==B[0] and B[1]):return
    if i==n:
        if c<B[0] or B[1] is None:B[:]=[c,col[:]]
        return
    for k in range(4):
        if all(col[j]!=k for j in adj[i] if j<i):col.append(k);rec(i+1,col,c+C[i][k],strict);col.pop()
rec(0,[],0,False)
# pass 2: lex smallest at that cost
cost=B[0];res=None
def lex(i,col,c):
    global res
    if res or c+suf[i]>cost:return
    if i==n:res=col[:];return
    for k in range(4):
        if all(col[j]!=k for j in adj[i] if j<i):col.append(k);lex(i+1,col,c+C[i][k]);col.pop()
lex(0,[],0)
a2=f"{cost}|{''.join(map(str,res))}";print(a1);print(a2)
go(10,[a1,a2])
