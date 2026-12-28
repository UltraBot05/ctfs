from drv import *
import collections
a,b=[list(x.values())[0] for x in load(2)]
D={}
for d in sorted({c['device'] for c in a['calibration']}):
    O=[(c['reference'],c['raw']) for c in a['calibration'] if c['device']==d];r=[]
    for g in a['gain_options']:
        for p in range(6,11):
            r+=[(n,g,bb,p) for bb,n in collections.Counter(y-g*t-t//p for t,y in O).most_common(2) if abs(bb)<=800]
    r.sort(reverse=True);print(d,len(O),r[:2]);D[d]=r[0][1:]
ev=[]
for e in a['events']:
    g,bb,p=D[e['device']];t0=int((e['raw']-bb)/(g+1/p))
    c=[t for t in range(t0-5,t0+6) if g*t+bb+t//p==e['raw']];assert len(c)==1;ev.append((c[0],e['id']))
assert len({t for t,_ in ev})==len(ev)
A1=','.join(i for _,i in sorted(ev))+'|'+';'.join(f'{d}:{g},{x},{p}' for d,(g,x,p) in D.items())
C=b['costs'];n=len(C);N=[[] for _ in C]
for u,v in b['edges']:N[max(u,v)].append(min(u,v))
lb=[0]*(n+1)
for i in range(n-1,-1,-1):lb[i]=lb[i+1]+min(C[i])
best=[10**9,None]
def rec(i,c,x):
    if c+lb[i]>=best[0]:return
    if i==n:best[:]=[c,x];return
    for k in range(4):
        if all(x[j]!=k for j in N[i]):rec(i+1,c+C[i][k],x+(k,))
rec(0,0,())
go(2,[A1,f"{best[0]}|"+''.join(map(str,best[1]))])
