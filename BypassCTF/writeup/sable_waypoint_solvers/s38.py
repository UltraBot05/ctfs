from drv import *
from modp import solve
import random,collections,itertools,zlib as Z
a,b=load(38);c=a['calibration.json'];k=a['capture.json'];b=b['observations.json'];p=c['modulus'];n=6
pm=[collections.Counter(i for r in c['channel_labels'] for i in range(n) if r['canonical'][i]==r['exported'][j]).most_common(1)[0] for j in range(n)];print(pm);pm=[x for x,_ in pm];assert len(set(pm))==n
def can(e):
    o=[0]*n
    for j,i in enumerate(pm):o[i]=e[j]
    return o
P=[(s['id'],s['stimulus'],can(s['exported'])) for s in c['samples']];random.seed(0);best=(0,)
for _ in range(20000):
    S=random.sample(P,n+1);M=[solve([x+[1,y[j]] for _,x,y in S],p) for j in range(n)]
    if None in M:continue
    f=lambda x:[(sum(u*v for u,v in zip(m,x))+m[n])%p for m in M]
    g=[i for i,x,y in P if f(x)==y]
    if len(g)>best[0]:best=(len(g),M,g)
    if len(g)>=len(P)-c['sample_faults']:break
q,M,g=best;print(q,len(P));bad=sorted(i for i,_,_ in P if i not in g)
fb=k['initial_feedback'];al=k['alphabet'];m=''
for B in k['blocks']:
    y=can(B);x=solve([M[j][:n]+[(y[j]-M[j][n])%p] for j in range(n)],p);m+=''.join(al[(u-v)%p] for u,v in zip(x,fb));fb=y
print(m,[Z.crc32(m[:l].encode())==k['crc32'] for l in range(len(m)-6,len(m)+1)])
m=next(m[:l] for l in range(len(m),0,-1) if Z.crc32(m[:l].encode())==k['crc32'])
p=b['p'];ct=collections.Counter()
for (s,i,o),(t,j,q) in itertools.combinations(b['probes'],2):
    r=solve([[s,i,o],[t,j,q]],p)
    if r:ct[tuple(r)]+=1
(A,B),z=ct.most_common(1)[0];print(A,B,z,len(b['probes']));s=b['terminal']
for u in reversed(b['inputs']):s=(s-B*u)*pow(A,-1,p)%p
go(38,[m+'|'+','.join(bad),str(s)])
