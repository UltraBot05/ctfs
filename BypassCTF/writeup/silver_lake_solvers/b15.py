from a0 import *
import random,zlib as Z
from collections import defaultdict,Counter
random.seed(3)
d=json.load(open('w15.json',encoding='utf-8'))['cases'];s=d[0]['observations'][0]['json'];p=s['p']
pr=defaultdict(list)
for L,x,y in s['probes']:pr[L].append((x,y))
F={}
for L,ps in pr.items():
    (x1,y1),(x2,y2)=ps[:2];a=(y2-y1)*pow(x2-x1,p-2,p)%p;b=(y1-a*x1)%p
    assert all((a*x+b)%p==y for x,y in ps);F[L]=(a,b)
for prog in (s['program'],s['program'][::-1]):
    A,B=1,0
    for L in prog:a,b=F[L];A,B=a*A%p,(a*B+b)%p
    x=(s['terminal']-B)*pow(A,p-2,p)%p
    if hashlib.sha256(str(x).encode()).hexdigest()==s['answer_sha256']:a1=str(x);print('ok',a1)
t=d[1]['observations'][0]['json'];Ex=t['examples']
mons=[()]+[(i,) for i in range(8)]+[(i,k) for i in range(8) for k in range(i+1,8)]
row=lambda x:[int(all(x>>i&1 for i in m)) for m in mons]
def gsolve(rows,rhs):
    m=len(mons);R=[int(''.join(map(str,r)),2)<<1|v for r,v in zip(rows,rhs)];piv=[]
    for c in range(m):
        bitc=1<<(m-c)
        k=next((k for k in range(len(R)) if R[k]&bitc and k not in [q for q,_ in piv]),None)
        if k is None:return None
        for q in range(len(R)):
            if q!=k and R[q]&bitc:R[q]^=R[k]
        piv.append((k,c))
    sol=[0]*m
    for k,c in piv:sol[c]=R[k]&1
    return sol
fn=[]
for b in range(8):
    best=None
    for _ in range(4000):
        S=random.sample(Ex,len(mons)+3);c=gsolve([row(x) for x,_ in S],[y>>b&1 for _,y in S])
        if c is None:continue
        bad=sum((sum(ci*r for ci,r in zip(c,row(x)))&1)!=(y>>b&1) for x,y in Ex)
        if best is None or bad<best[0]:best=(bad,c)
    fn.append(best[1]);print(b,best[0])
perm=[sum(((sum(ci*r for ci,r in zip(fn[b],row(x)))&1)<<b) for b in range(8)) for x in range(256)]
print('bijective',len(set(perm))==256)
inv={y:x for x,y in enumerate(perm)};msg=bytes(inv[c] for c in t['ciphertext'])
print(msg,Z.crc32(msg)==t['crc32'])
a2=msg.decode()+'|'+bytes(perm).hex()
go(16,[a1,a2])
