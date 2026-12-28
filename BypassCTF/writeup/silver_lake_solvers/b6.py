from a0 import *
from itertools import combinations
from functools import lru_cache
d=json.load(open('w6.json',encoding='utf-8'))['cases'];v=d[0]['observations'][0]['json'];It=v['items']
def part(cls):
    r={(0,0):[()]}
    for c in cls:
        g=[x for x in It if x['class']==c];n={}
        for s in combinations(g,v['class_counts'][c]):
            dm=sum(x['mass'] for x in s);df=sum(x['flux'] for x in s);ids=tuple(x['id'] for x in s)
            for (m,f),L in r.items():n.setdefault((m+dm,f+df),[]).extend(l+ids for l in L)
        r=n
    return r
A=part([0,1,2]);B=part([3,4]);S=[]
for (m,f),L in B.items():
    for a in A.get((v['total_mass']-m,v['total_flux']-f),[]):S+=[a+b for b in L]
print(len(S));a1=','.join(sorted(S[0]))
J=d[1]['observations'][0]['json']['jobs'];nj=len(J)
def bound(p,jr,mr):
    b=max(max(jr),max(mr))
    for i in range(nj):b=max(b,jr[i]+sum(t for _,t in J[i][p[i]:]))
    for m in range(3):b=max(b,mr[m]+sum(t for i in range(nj) for mm,t in J[i][p[i]:] if mm==m))
    return b
@lru_cache(None)
def can(p,jr,mr,L): # can finish within makespan L
    if all(x==3 for x in p):return ()
    if bound(p,jr,mr)>L:return None
    for i in range(nj):
        if p[i]<3:
            m,t=J[i][p[i]];e=max(jr[i],mr[m])+t
            r=can(p[:i]+(p[i]+1,)+p[i+1:],jr[:i]+(e,)+jr[i+1:],mr[:m]+(e,)+mr[m+1:],L)
            if r is not None:return (i,)+r
    return None
L=0
while (seq:=can((0,)*nj,(0,)*nj,(0,)*3,L)) is None:L+=1
a2=f"{L}|{','.join(map(str,seq))}";print(a1,a2)
go(7,[a1,a2])
