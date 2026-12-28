from a0 import *
from collections import Counter,defaultdict
d=json.load(open('w12.json',encoding='utf-8'))['cases'];j=d[0]['observations'][0]['json']
R=defaultdict(list)
for a,b,h in j['replicates']:R[frozenset((a,b))].append(h)
D={}
for k,v in R.items():
    (h,c),=Counter(v).most_common(1);assert len(v)==7 and c>=5,v;D[k]=h
cl=[frozenset([x]) for x in j['leaves']];m=[]
while len(cl)>1:
    h,a,b=min((max(D[frozenset((x,y))] for x in A for y in B),i,k) for i,A in enumerate(cl) for k,B in enumerate(cl) if i<k)
    # ultrametric check: all cross distances equal
    assert {D[frozenset((x,y))] for x in cl[a] for y in cl[b]}=={h}
    n=cl[a]|cl[b];m.append((h,n));cl=[c for i,c in enumerate(cl) if i not in(a,b)]+[n]
a1=';'.join(f"{h}:{','.join(sorted(n))}" for h,n in sorted(m))
s=d[1]['observations'][0]['json'];N=s['names'];C=s['constraints']
def chk(c,p,gm):
    x,y=p[c['a']],p[c['b']];k=c['kind'];v=c['value']
    if k=='distance':return abs(x-y)==v
    if k=='before':return int(x<y)==v
    if k=='parity':return abs(x-y)%2==v
    return abs(x-y)==v if gm=='eq' else abs(x-y)>=v
for gm in ('eq','ge'):
    sols=[]
    def rec(i,p,used):
        if any(c['a'] in p and c['b'] in p and not chk(c,p,gm) for c in C):return
        if i==len(N):sols.append(dict(p));return
        for sl in range(10):
            if sl not in used:p[N[i]]=sl;rec(i+1,p,used|{sl});del p[N[i]]
    rec(0,{},set());print(gm,len(sols))
    if len(sols)==1:a2=','.join(sorted(N,key=sols[0].get));print(a2);go(13,[a1,a2])
