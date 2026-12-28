import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
import zlib,random,itertools
random.seed(3); a,b=load(16); j=obs(a); E=j['examples']; prs=list(itertools.combinations(range(8),2))
def mon(x): 
    v=1
    for i in range(8): v|=(x>>i&1)<<(i+1)
    for k,(i,q) in enumerate(prs): v|=((x>>i)&(x>>q)&1)<<(9+k)
    return v
par=lambda v:v.bit_count()&1; Mn=[mon(x) for x in range(256)]; fs=[]
for o in range(8):
    D=[(Mn[x],y>>o&1) for x,y in E]; best=(999,)
    for _ in range(4000):
        B={}; random.shuffle(D)
        for x,y in D:
            v=x|y<<37
            for p,w in B.items():
                if v>>p&1: v^=w
            lo=v&(1<<37)-1
            if not lo: continue
            p=lo.bit_length()-1
            for q in B:
                if B[q]>>p&1: B[q]^=v
            B[p]=v
            if len(B)==37: break
        m=sum(1<<p for p,w in B.items() if w>>37&1); best=min(best,(sum(par(m&x)!=y for x,y in D),m))
        if best[0]<=12 and _>40: break
    print(o,best[0],len(B)); fs.append(best[1])
P=[sum(par(f&Mn[x])<<o for o,f in enumerate(fs)) for x in range(256)]; print('perm',len(set(P)))
m=bytes(P.index(c) for c in j['ciphertext']); print(m,zlib.crc32(m)==j['crc32']); A1=m.decode()+'|'+bytes(P).hex()
j=obs(b); R=j['rows']; p=2**61-1; found=None
f=lambda x,u,v:[1]+x+[x[u]*x[v]]
while not found:
    s8=random.sample(R,8)
    for u,v in itertools.combinations(range(6),2):
        c,nl=solve_mod([f(r['features'],u,v)+[r['output']%p] for r in s8],p)
        if nl!=0: continue
        c=[q-p if q>p//2 else q for q in c]
        if max(map(abs,c))>j['bound']: continue
        bad=[r['id'] for r in R if sum(q*w for q,w in zip(c,f(r['features'],u,v)))!=r['output']]
        if len(bad)<=j['corrupt_rows']: found=(u,v,c,bad)
print(found); u,v,c,bad=found
finish(16,[A1,f"{u},{v}|{','.join(map(str,c))}|{','.join(sorted(bad))}"])
