import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
import random,collections
a,b=load(1); j=obs(a); T=j['terminals']; n=len(T); D={}
for i in range(n): D[i,i+1]={s:(j['leaf_costs'][s][T[i]],f'{s}({T[i]})') for s in j['symbols']}
for L in range(2,n+1):
    for i in range(n-L+1):
        c={}
        for k in range(i+1,i+L):
            l,r=D[i,k],D[k,i+L]
            for p,x,y,w in j['rules']:
                if x in l and y in r:
                    v=l[x][0]+r[y][0]+w
                    if p in c and v>c[p][0]: continue
                    v=(v,f'{p}({l[x][1]},{r[y][1]})')
                    if p not in c or v<c[p]: c[p]=v
        D[i,i+L]=c
A1='%d|%s'%D[0,n][j['root']]
C=obs(b,0);A=obs(b,1);B=obs(b,2); q=C['quantum']
perm=collections.Counter(tuple(f['canonical'].index(v) for v in f['sensor_b']) for f in C['feature_pairs'] if len(set(f['canonical']))==8 and set(f['canonical'])==set(f['sensor_b'])).most_common(2); print(perm); perm=perm[0][0]
G=[(g,h) for g in C['gain_options'] for h in range(C['bias_bounds'][0],C['bias_bounds'][1]+1) if sum((g*r['level']+h)//q*q!=r['reading'] for r in C['gain_calibration'])<=C['gain_faults']]; print(G)
Br=[]
for r in B['rows']:
    x=[0]*8
    for i,k in enumerate(perm): x[k]=r['features'][i]
    Br.append((r['id'],x,r['reading']))
random.seed(1); p=2**31-1; seen=set(); sols=[]; R=A['rows']; f=lambda c,x:c[0]+sum(u*v for u,v in zip(c[1:],x))
for _ in range(60000):
    s,nl=solve_mod([[1]+r['features']+[r['reading']%p] for r in random.sample(R,9)],p)
    if nl!=0: continue
    s=tuple(v-p if v>p//2 else v for v in s)
    if s in seen or max(map(abs,s))>27: continue
    seen.add(s); ba=[r['id'] for r in R if f(s,r['features'])!=r['reading']]
    for g,h in G:
        bb=[i for i,x,y in Br if (g*f(s,x)+h)//q*q!=y]
        if len(ba)<40: print(s,len(ba),g,h,len(bb))
        if len(ba)==A['bad_count'] and len(bb)==B['bad_count']: sols.append((s,g,h,ba+bb))
    if sols: break
print(len(sols)); s,g,h,bad=sols[0]; J=lambda v:','.join(map(str,v))
finish(1,[A1,f"{J(s)}|{J(perm)}|{g},{h}|{J(sorted(bad))}"])
