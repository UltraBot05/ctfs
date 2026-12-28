from drv import *
import collections
a,b=load(47);a=a['observations.json'];b=b['parse.json'];p=10007;K={};bad=0
for c in sorted({x[0] for x in a['calibration']}):
    P=[(x,y) for d,x,y in a['calibration'] if d==c]
    n,s,o=max((v,s,o) for s in range(2,8) for o,v in [collections.Counter((y-s*x)%p for x,y in P).most_common(1)[0]]);K[c]=(s,o);bad+=len(P)-n;print(c,len(P),n,s,o)
print('bad',bad);E=collections.defaultdict(list)
for c,e,r in a['logs']:s,o=K[c];E[e].append((r-o)*pow(s,-1,p)%p)
for e,v in E.items():print(e,v)
T={}
for e,v in E.items():
    c=collections.Counter(v).most_common(1)[0]
    if c[1]>=2 and 1000<=c[0]<=4000:T[e]=c[0]
A1=','.join(sorted(T,key=T.get));print(len(T),len(E),len(set(T.values())))
w=b['terminals'];n=len(w);D={}
for i in range(n):D[i,i+1]={s:(b['leaf_costs'][s][w[i]],f'{s}({w[i]})') for s in b['symbols']}
for L in range(2,n+1):
    for i in range(n-L+1):
        d={}
        for k in range(i+1,i+L):
            l,r=D[i,k],D[k,i+L]
            for x,y,z,c in b['rules']:
                if y in l and z in r:
                    q=c+l[y][0]+r[z][0]
                    if x not in d or q<=d[x][0]:
                        t=(q,f'{x}({l[y][1]},{r[z][1]})')
                        if x not in d or t<d[x]:d[x]=t
        D[i,i+L]=d
c,t=D[0,n][b['root']];go(47,[A1,f'{c}|{t}'])
