from drv import *
d=json.load(open('p2.json'))['data'];P,C,V,B=d['parent'],d['cost'],d['value'],d['budget']
ch=[[] for _ in P]
for i,p in enumerate(P):
    if p is not None: ch[p].append(i)
NI=-10**9
def f(u,dp):  # dp[c]=best with exact cost c; returns after optionally taking subtree u
    t=[NI]*(B+1)
    for c in range(B+1-C[u]):
        if dp[c]>NI:t[c+C[u]]=dp[c]+V[u]
    for w in ch[u]: t=[max(a,b) for a,b in zip(t,f(w,t))]
    return t
r=f(0,[0]+[NI]*B)
m=max(r);step(3,[m,r.index(m)])
