from a0 import *
d=json.load(open('w18.json',encoding='utf-8'))['cases'];s=d[0]['observations'][0]['json'];B=s['bases'];n=len(B)
def dig(N):
    o=[]
    for b in B:o.append(N%b);N//=b
    return o
cand=[set(range(n)) for _ in range(n)]
for N,e in s['probes']:
    g=dig(N)
    for k in range(n):cand[k]&={i for i in range(n) if g[i]==e[k]}
print([len(c) for c in cand]);perm=[next(iter(c)) for c in cand]
D=[0]*n
for k,i in enumerate(perm):D[i]=s['target'][k]
N=0
for i in reversed(range(n)):N=N*B[i]+D[i]
a1=str(N);print(hashlib.sha256(a1.encode()).hexdigest()==s['answer_sha256'])
t=d[1]['observations'][0]['json'];W=t['weights'];m=len(W);h=m//2
def half(idx):
    r={}
    for mask in range(1<<len(idx)):
        sel=[idx[i] for i in range(len(idx)) if mask>>i&1]
        r.setdefault((len(sel),sum(W[i] for i in sel),sum((i+1)**3 for i in sel)),[]).append(sel)
    return r
L=half(list(range(h)));R=half(list(range(h,m)));sol=[]
for (c,w,q),ls in L.items():
    for rs in R.get((15-c,t['sum']-w,t['check']-q),[]):sol+=[sorted(a+rs) for a in ls]
print(len(sol));a2=','.join(map(str,sol[0]));print(hashlib.sha256(a2.encode()).hexdigest()==t['answer_sha256'])
go(19,[a1,a2])
