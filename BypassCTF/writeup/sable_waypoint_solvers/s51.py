from drv import *
import itertools
from functools import lru_cache
b,a=load(51);a=a["schedule.json"];b=b["parse.json"]
J,C=a['jobs'],a['crews'];n=len(J);opt=[]
for c,cr in enumerate(C):
    L=[]
    for i,j in itertools.permutations(range(n),2):
        f,g=a['fees'][c][i],a['fees'][c][j]
        if f is None or g is None:continue
        tr=a['initial_travel'][c][i];s=max(J[i]['earliest'],cr['ready']+tr);e=s+J[i]['duration']
        s2=max(J[j]['earliest'],e+a['transfer_time'][i][j]);e2=s2+J[j]['duration']
        if e>J[i]['latest_finish'] or e2>J[j]['latest_finish']:continue
        r=0
        if J[i]['equipment']:r|=(1<<e)-(1<<s)
        if J[j]['equipment']:
            q=(1<<e2)-(1<<s2);assert not r&q;r|=q
        L.append((f+g+a['transfer_fee'][i][j]+tr*a['travel_charge'],i,j,1<<i|1<<j,r))
    opt.append(sorted(L))
@lru_cache(None)
def lb(c,m):
    if c==len(C):return 0
    return min((o[0]+lb(c+1,m|o[3]) for o in opt[c] if not m&o[3]),default=10**9)
best=[10**9,None]
def rec(c,m,r,co,v):
    if co+lb(c,m)>best[0]:return
    if c==len(C):
        if (co,v)<(best[0],best[1] or ((99,99),)):best[:]=[co,v]
        return
    for o in opt[c]:
        if not m&o[3] and not r&o[4]:rec(c+1,m|o[3],r|o[4],co+o[0],v+((o[1],o[2]),))
rec(0,0,0,0,());print(best,list(map(len,opt)))
A1='|'.join(f"{C[c]['id']}:{J[i]['id']}>{J[j]['id']}" for c,(i,j) in enumerate(best[1]))+f'|{best[0]}'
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
c,t=D[0,n][b['root']]
go(51,[f"{c}|{t}",A1])
