from a0 import *
from ff import solve
import random;random.seed(1)
d=json.load(open('w10.json',encoding='utf-8'))['cases'];s=d[0]['observations'][0]['json'];p=s['p']
pts=[]
for a,b,y in s['shares']:
    xs=[x for x in range(1,101) if (x*x+17*x+9)%p==a and (x**3+3*x)%p==b];assert len(xs)==1;pts.append((xs[0],y))
ev=lambda c,x:sum(ci*pow(x,i,p) for i,ci in enumerate(c))%p
while 1:
    S=random.sample(pts,12);c=solve([[pow(x,i,p) for i in range(12)] for x,_ in S],[y for _,y in S],p)
    if c and sum(ev(c,x)==y for x,y in pts)==len(pts)-9:break
a1=','.join(map(str,c));print(hashlib.sha256(a1.encode()).hexdigest()==s['answer_sha256'])
r=d[1]['observations'][0]['json'];q=r['modulus'];K=r['order'];T=r['traces']
eqs=[([t[10-i] for i in range(K)],t[11]) for t in T]
def sim(c,seed,n):
    v=list(seed)
    for _ in range(n):v.append(sum(ci*v[-1-i] for i,ci in enumerate(c))%q)
    return v
while 1:
    S=random.sample(eqs,K);c=solve([a for a,_ in S],[b for _,b in S],q)
    if c and all(sum(x!=y for x,y in zip(sim(c,t[:K],len(t)-K),t))==1 for t in T):break
a2=','.join(map(str,c))+'|'+','.join(map(str,sim(c,r['terminal_seed'],r['forecast_count'])[K:]))
print(a2);go(11,[a1,a2])
