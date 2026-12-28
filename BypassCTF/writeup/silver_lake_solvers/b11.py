from a0 import *
from collections import Counter,defaultdict
import numpy as np,zlib as Z
d=json.load(open('w11.json',encoding='utf-8'))['cases'];j=d[0]['observations'][0]['json'];rec=d[0]['observations'][1]['json']
S=j['states'];A=j['input_symbols'];Tr=j['traces']
out={}
for t in Tr:
    k=(t['start'],t['inputs'][0])
    assert out.setdefault(k,t['outputs'][0])==t['outputs'][0]
print(len(out))
by=defaultdict(list)
for t in Tr:by[t['start'],t['inputs'][0]].append(t)
dl={}
for k,L in by.items():
    c=Counter()
    for t in L:
        for s in S:
            if out.get((s,t['inputs'][1]))==t['outputs'][1]:c[s]+=1
    dl[k]=c.most_common(1)[0][0]
def score(t,s1):
    s=s1;m=0
    for i,(a,o) in enumerate(zip(t['inputs'][1:],t['outputs'][1:]),1):
        if i>=2:m+=out[s,a]==o
        s=dl.get((s,a))
        if s is None:return m
    return m+3*(s==t['end'])
for it in range(10):
    new={k:max(S,key=lambda s1:sum(score(t,s1) for t in L)) for k,L in by.items()}
    if new==dl:break
    dl=new
bad=0
for t in Tr:
    s=t['start']
    for i,(a,o) in enumerate(zip(t['inputs'],t['outputs'])):
        if i!=1 and out[s,a]!=o:bad+=1
        s=dl[s,a]
    bad+=s!=t['end']
print('inconsistencies',bad,len(dl))
s=rec['initial'];inp=''
for o in rec['encoded']:
    a=next(a for a in A if out[s,a]==o);inp+=a;s=dl[s,a]
print(s==rec['terminal'],Z.crc32(inp.encode())==rec['crc32'])
tab='\n'.join(f"{s},{a},{out[s,a]},{dl[s,a]}" for s in S for a in A)
a1=inp+'|'+hashlib.sha256(tab.encode()).hexdigest()
b=d[1]['observations'][0]['json'];It=b['items'];B=b['budgets'];n=len(It)
f=[None]*(n+1);f[n]=np.zeros([x+1 for x in B],dtype=np.int64)
for k in range(n-1,-1,-1):
    g=f[k+1].copy();c=It[k]['costs'];v=It[k]['value']
    g[c[0]:,c[1]:,c[2]:]=np.maximum(g[c[0]:,c[1]:,c[2]:],f[k+1][:B[0]+1-c[0],:B[1]+1-c[1],:B[2]+1-c[2]]+v);f[k]=g
R=int(f[0][tuple(B)]);V=R;bb=list(B);sel=[];k=0
while R:
    for jx in range(k,n):
        c=It[jx]['costs']
        if all(x<=y for x,y in zip(c,bb)) and It[jx]['value']+f[jx+1][tuple(y-x for x,y in zip(c,bb))]==R:
            sel.append(It[jx]['id']);R-=It[jx]['value'];bb=[y-x for x,y in zip(c,bb)];k=jx+1;break
a2=f"{V}|{','.join(sel)}";print(a1);print(a2)
go(12,[a1,a2])
