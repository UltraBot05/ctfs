from a0 import *
from collections import Counter,defaultdict
from itertools import permutations
d=json.load(open('w1.json',encoding='utf-8'))['cases'];j=d[0]['observations'][0]['json']
N=defaultdict(Counter);V=defaultdict(Counter);T={'es':'future','ak':'past','um':'present'}
def parse(u):
    w=u.split();t=next(T[k] for x in w for k in T if not x.startswith(('qu','za')) and x.endswith(k))
    vb=next(x for x in w if not x.startswith(('qu','za')))
    return w,t,vb[:-2],next(x[2:] for x in w if x.startswith('qu')),next(x[2:] for x in w if x.startswith('za'))
for e in j['examples']:
    w,t,v,s,o=parse(e['utterance']);g=e['gloss'];assert g[5]==t
    if g[0]!='?':N[s][(g[0],g[1])]+=1
    if g[3]!='?':N[o][(g[3],g[4])]+=1
    if g[2]!='?':V[v][g[2]]+=1
amb=[(k,c) for k,c in list(N.items())+list(V.items()) if len(c)>1];print('ambiguous',amb)
out=[]
for q in j['queries']:
    w,t,v,s,o=parse(q)
    out.append('-'.join([*N[s].most_common(1)[0][0],V[v].most_common(1)[0][0],*N[o].most_common(1)[0][0],t]))
a1='|'.join(out);print(a1)
p=d[1]['observations'][0]['json'];L,R,C=p['left_preferences'],p['right_preferences'],p['costs']
rk=lambda P:[{x:i for i,x in enumerate(r)} for r in P];lr,rr=rk(L),rk(R)
def stable(m):
    inv={r:l for l,r in enumerate(m)}
    return not any(lr[l][r]<lr[l][m[l]] and rr[r][l]<rr[r][inv[r]] for l in range(9) for r in range(9))
c,m=min((sum(C[i][x] for i,x in enumerate(m)),m) for m in permutations(range(9)) if stable(m))
a2=f"{c}|{','.join(map(str,m))}";print(a2)
go(2,[a1,a2])
