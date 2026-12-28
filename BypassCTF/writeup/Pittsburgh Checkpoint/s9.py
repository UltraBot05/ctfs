import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
a,b=load(9); j=obs(a); s=[int(v) for v in j['terminal']]
for i,k,c in reversed(j['operations']): s[i]-=c*s[k]**2
j=obs(b); inv={z:y for _,y,z in j['probes']}
finish(9,[','.join(map(str,s)),','.join(str(inv[t]) for t in j['target'])])
