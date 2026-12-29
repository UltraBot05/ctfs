import json,collections,sys
import numpy as np
j=json.load(open('p14/1_short-reads.json'));k,L=j['k'],j['length']
rc=lambda s:s[::-1].translate(str.maketrans('ACGT','TGCA'))
can=lambda s:min(s,rc(s))
C=collections.Counter(can(r) for r in j['reads'])
M={x:int(n/j['nominal_depth']+0.5) for x,n in C.items()};M={x:n for x,n in M.items() if n}
print(sum(M.values()),L)
pairs=[]
for b in json.load(open('p14/1_paired-reads.json'))['bridges']:
    pairs.append([(b['left'],b['right'],b['start_distance']),(rc(b['right']),rc(b['left']),b['start_distance'])])
def pairs_ok(s):
    c=s+s[:k-1];pos=collections.defaultdict(list)
    for i in range(L): pos[c[i:i+k]].append(i)
    return all(any(c2 for a,b,d in p for i in pos.get(a,[]) for c2 in [c[(i+d)%L:(i+d)%L+k]==b]) for p in pairs)
sys.setrecursionlimit(5000)
A=j['anchor'];M[can(A)]-=1;sols=set();steps=0
def go(s):
    global steps
    steps+=1
    if steps>30_000_000 or len(sols)>1: return
    if len(s)==L+k-1:
        if s[L:]==A[:k-1] and pairs_ok(s[:L]): sols.add(s[:L])
        return
    for b in 'ACGT':
        w=s[-(k-1):]+b;n=len(s)+1
        if n>L and b!=A[n-L-1]: continue
        c=can(w)
        if M.get(c,0)>0:
            M[c]-=1;go(s+b);M[c]+=1
go(A)
print(steps,len(sols));assert len(sols)==1
json.dump(sols.pop(),open('a27.json','w'))
j=json.load(open('p14/2_budgets.json'));it=sorted(j['items'],key=lambda x:x['id']);B=j['budgets']
dp=[np.zeros([b+1 for b in B],np.int32)]
for x in it[::-1]:
    d=dp[-1].copy();c=x['costs']
    if all(c[i]<=B[i] for i in range(3)):
        s=tuple(slice(v,None) for v in c);t=tuple(slice(0,B[i]+1-c[i]) for i in range(3))
        d[s]=np.maximum(d[s],dp[-1][t]+x['value'])
    dp.append(d)
r=list(B);n=len(it);sel=[];best=int(dp[n][tuple(r)])
for i,x in enumerate(it):
    c=x['costs'];rest=dp[n-i-1]
    if all(c[q]<=r[q] for q in range(3)) and rest[tuple(r[q]-c[q] for q in range(3))]+x['value']==dp[n-i][tuple(r)]:
        sel.append(x['id']);r=[r[q]-c[q] for q in range(3)]
a=f"{best}|{','.join(sel)}";print(a);json.dump(a,open('a28.json','w'))
