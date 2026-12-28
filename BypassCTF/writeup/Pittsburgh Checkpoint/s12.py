import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
random.seed(1); a,b=load(12); j=obs(a); p=2**31-1; w,h=j['width'],j['height']; M=j['measurements']
base=[[int(i//w==r) for i in range(w*h)]+[j['row_totals'][r]] for r in range(h)]+[[int(i%w==c) for i in range(w*h)]+[j['column_totals'][c]] for c in range(w)]
while 1:
    s,nl=solve_mod(base+[m['mask']+[m['reading']] for m in random.sample(M,25)],p)
    if nl==0 and max(s)<=j['max_cell']:
        bad=[m['id'] for m in M if sum(u*v for u,v in zip(m['mask'],s))!=m['reading']]
        if len(bad)==j['faults']: break
A1=''.join(map(str,s))+'|'+','.join(sorted(bad))
j=obs(b); p=j['p']; F={}
for l in set(j['program']):
    P=[(x,y) for c,x,y in j['probes'] if c==l]
    r=collections.Counter((A,(y-A*x)%p) for (x,y),(u,v) in itertools.combinations(P,2) if x!=u for A in [(y-v)*pow(x-u,-1,p)%p]).most_common(2); print(l,len(P),r); F[l]=r[0][0]
x=j['terminal']
for l in reversed(j['program']): A,B=F[l]; x=(x-B)*pow(A,-1,p)%p
finish(12,[A1,str(x)])
