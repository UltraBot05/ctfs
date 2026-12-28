import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
random.seed(1); a,b=load(14); j=obs(a); V=j['nodes'];n=len(V);T=j['probe_tests'];p=2**31-1
pm=collections.Counter(tuple(c.index(v) for v in e) for c,e in j['label_calibration'] if sorted(c)==sorted(e)).most_common(2); print(pm[0][1],pm[1][1]); pm=pm[0][0]
A=[None]*n
for o in range(n):
    while 1:
        s,nl=solve_mod([t['probe']+[t['measured'][o]%p] for t in random.sample(T,n)],p)
        if nl==0 and set(s)<={0,1} and sum(sum(u*v for u,v in zip(s,t['probe']))!=t['measured'][o] for t in T)<=j['max_corrupt_per_channel']: break
    A[pm[o]]=s
assert all(A[i][k]==A[k][i] for i in range(n) for k in range(n)) and not any(A[i][i] for i in range(n)); E=[f'{V[i]}>{V[k]}' for i in range(n) for k in range(i+1,n) if A[i][k]]; print(len(E),'edges, symmetric')
finish(14,[','.join(E)+'|'+','.join(map(str,pm)),kernel(b)])
