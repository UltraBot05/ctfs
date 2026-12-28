from drv import *
import itertools,numpy as np,zlib as Z
a,b=load(42);a=a['chronology.json'];b=b['observations.json'];O=[]
for g,G in enumerate(a['groups']):
    m=sorted(G['members']);o=[]
    for p in itertools.permutations(range(4*g,4*g+4)):
        q=dict(zip(m,p))
        if sum((i+1)*x for i,x in enumerate(p))==G['weighted'] and all(q[x]<q[y] for x,y in a['precedence'] if x in q and y in q):o.append(sorted(m,key=q.get))
    O.append(o)
print(list(map(len,O)));S=set()
for c in itertools.product(*O):
    s=','.join(sum(c,[]));
    if Z.crc32(s.encode())==a['order_crc32']:S.add(s)
print(len(S))
W=b['weights'];n=len(W);h=n//2
def sums(r):
    s=np.zeros(1,np.int64);c=s.copy();k=s.copy()
    for i in r:s=np.r_[s,s+W[i]];c=np.r_[c,c+(i+1)**3];k=np.r_[k,k+1]
    return s,c,k
A,B=sums(range(h)),sums(range(h,n));key=lambda s,c,k:(s*(1<<24)+c)*64+k if False else s*50000017+c*101+k
T=key(b['sum'],b['check'],15);kb=key(*B);o=np.argsort(kb);w=T-key(*A);p=np.minimum(np.searchsorted(kb,w,sorter=o),len(o)-1);H=np.where(kb[o[p]]==w)[0];R=[]
for u in H:
    v=int(o[p[u]]);s=[i for i in range(h) if u>>i&1]+[h+i for i in range(n-h) if v>>i&1]
    if sum(W[i] for i in s)==b['sum'] and sum((i+1)**3 for i in s)==b['check'] and len(s)==15:R.append(','.join(map(str,s)))
print(len(R));go(42,[S.pop(),R[0]])
