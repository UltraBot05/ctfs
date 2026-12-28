from drv import *
d=json.load(open('p20.json'))['data'];P,V=d['parent'],d['values'];o=[]
def up(u):
    r=[]
    while u!=-1:r.append(u);u=P[u]
    return r
for q,a,b in d['operations']:
    if q=='set':V[a]=b;continue
    A,B=up(a),up(b);l=next(x for x in A if x in B)
    p=[V[x] for x in set(A)^set(B)|{l}];o.append([sum(p),max(p)])
step(21,o)
