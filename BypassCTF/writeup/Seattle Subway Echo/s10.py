import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
import random,itertools,collections
random.seed(1)
def aff(P,p):
    return max((sum((g*x+(y1-g*x1)-y)%p==0 for x,y in P),g,(y1-g*x1)%p) for (x1,y1),(x2,y2) in itertools.combinations(P,2) if (x1-x2)%p for g in [(y1-y2)*pow(x1-x2,-1,p)%p])
a,b=load(10); cap=obs(a,0); cal=obs(a,1); rs=[]; R={r['channel']:r['captured'] for r in cap['records']}
for c in cal['channels']:
    p=c['modulus'];n,g,h=aff(c['test_vectors'],p); assert n>=11; rs.append((c['channel'],p,(R[c['channel']]-h)*pow(g,-1,p)%p))
while 1:
    N=0;M=1
    for _,p,r in random.sample(rs,16): N+=M*((r-N)*pow(M,-1,p)%p); M*=p
    if N<2**150:
        bad=[c for c,p,r in rs if N%p!=r]
        if len(bad)<=5: break
print(hashlib.sha256(N.to_bytes(19,'big')).hexdigest()==cap['sha256'],bad); A1=f"{N}|{','.join(sorted(bad))}"
B=obs(b,0);m=obs(b,1); lo,hi=B['prime_interval']; D=m['degree']
p=max((sum((x*y+c-r)%q==0 for x,y,c,r in B['register_tests']),q) for q in range(lo,hi+1) if all(q%d for d in range(2,258))); print(p); p=p[1]
n,g,h=aff(B['tag_calibration'],p); print(n,len(B['tag_calibration']),g,h)
rows=[((r['tag']-h)*pow(g,-1,p)%p,*r['pair']) for r in m['rows']]; e=m['corrupted_pairs']
Sm,b1=bw([(x,(u+v)%p) for x,u,v in rows],D,e,p); Pr,b2=bw([(x,u*v%p) for x,u,v in rows],2*D,e,p); print(sorted(b1)==sorted(b2),len(b1))
mul=lambda a,b:[sum(a[i]*b[k-i] for i in range(len(a)) if 0<=k-i<len(b))%p for k in range(len(a)+len(b)-1)]
Q=[(u-4*v)%p for u,v in zip(mul(Sm,Sm),Pr)]; rt=next(z for z in range(p) if z*z%p==Q[-1]); d=[0]*D+[rt]; i2=pow(2*rt,-1,p)
for k in range(D-1,-1,-1): d[k]=(Q[k+D]-sum(d[i]*d[k+D-i] for i in range(k+1,D)))*i2%p
assert mul(d,d)==Q; h2=pow(2,-1,p)
f1=[(s+t)*h2%p for s,t in zip(Sm,d)]; f2=[(s-t)*h2%p for s,t in zip(Sm,d)]; assert mul(f1,f2)==Pr
f1,f2=sorted((f1,f2)); J=lambda v:','.join(map(str,v))
finish(10,[A1,f"{p},{g},{h}|{J(f1)}|{J(f2)}|{J(sorted(b1))}"])
