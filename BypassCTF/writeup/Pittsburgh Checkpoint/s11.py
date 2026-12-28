import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
a,b=load(11); j=obs(a); p=j['p']; N=len(j['terminal']); G=collections.defaultdict(list)
for l,x,y in j['probes']: G[l].append((x,y))
M={}
for l,P in G.items():
    r=[]
    for i in range(N):
        Q=[(x,(y[i]-x[i])%p) for x,y in P if all(x[k]==y[k] for k in range(N) if k!=i)]
        for k in range(N):
            if k==i: continue
            for (x,u),(z,v) in itertools.combinations(Q,2):
                if x[k]!=z[k]:
                    A=(u-v)*pow(x[k]-z[k],-1,p)%p; B=(u-A*x[k])%p
                    if A: r.append((sum((A*w[k]+B-d)%p==0 for w,d in Q),i,k,A,B))
    r=sorted(set(r),reverse=True); print(l,len(P),r[0],r[1][0]); M[l]=r[0][1:]
s=list(j['terminal'])
for l in reversed(j['program']): i,k,A,B=M[l]; s[i]=(s[i]-A*s[k]-B)%p
finish(11,[','.join(map(str,s)),circ(obs(b))])
