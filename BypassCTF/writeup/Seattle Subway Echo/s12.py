import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
import random,collections
random.seed(1); a,b=load(12); j=obs(a); p=j['modulus']; T=j['traces']
def ev(c,s,n):
    h=list(s)
    for _ in range(n): h.append(sum(u*v for u,v in zip(c,reversed(h[-11:])))%p)
    return h[11:]
while 1:
    q=random.sample(T,11); c,nl=solve_mod([t[10::-1]+[t[11]] for t in q],p)
    if c and nl==0:
        m=[sum(u!=v for u,v in zip(ev(c,t[:11],7),t[11:])) for t in T]
        if max(m)<=1: break
print(collections.Counter(m)); J=lambda v:','.join(map(str,v)); A1=J(c)+'|'+J(ev(c,j['terminal_seed'],j['forecast_count']))
j=obs(b); p=j['modulus']; D={}
for r in j['readings']: D[r['a'],r['b']]=r['delta']; D[r['b'],r['a']]=-r['delta']
A,v=j['anchor']; ph={}
for n in j['nodes']:
    if n==A: ph[n]=v; continue
    q=collections.Counter([(v+D[A,n])%p]+[(v+D[A,k]+D[k,n])%p for k in j['nodes'] if k not in(A,n)]).most_common(2); assert q[0][1]>q[1][1]+8,q; ph[n]=q[0][0]
bad=sorted(r['id'] for r in j['readings'] if (ph[r['b']]-ph[r['a']]-r['delta'])%p); print(len(bad),j['faults'])
finish(12,[A1,J(ph[n] for n in j['nodes'])+'|'+J(bad)])
