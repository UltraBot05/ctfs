from drv import *
import collections,itertools
a,b=load(46);a=a['observations.json'];B=a['bases'];n=len(B)
def dg(v):
    o=[]
    for q in B:o.append(v%q);v//=q
    return o
P=[(dg(x),y) for x,y in a['probes']];pm=[max((sum(d[i]==y[j] for d,y in P),i) for i in range(n)) for j in range(n)];print(pm,len(P))
d=[0]*n
for j,(_,i) in enumerate(pm):d[i]=a['target'][j]
v=0
for q,z in zip(B[::-1],d[::-1]):v=v*q+z
C=b['relative-control.json'];S=b['beacon-ranges.json'];T={'F0':((1,1,1),(0,1,2),(0,0,0))}
ap=lambda t,x:tuple(t[0][i]*x[t[1][i]]+t[2][i] for i in range(3))
while len(T)<len(C['frames']):
    best=(0,)
    for f in C['frames']:
        if f in T:continue
        pr=[(t['b_local'],ap(T[t['a']],t['a_local'])) for t in C['ties'] if t['b']==f and t['a'] in T]+[(t['a_local'],ap(T[t['b']],t['b_local'])) for t in C['ties'] if t['a']==f and t['b'] in T]
        if not pr:continue
        ax=[max((collections.Counter(g[i]-s*x[j] for x,g in pr).most_common(1)[0][::-1]+(s,j) for s in(1,2,3,-1,-2,-3) for j in range(3)),key=lambda z:z[0]) for i in range(3)]
        t=(tuple(z[2] for z in ax),tuple(z[3] for z in ax),tuple(z[1] for z in ax));c=sum(ap(t,x)==g for x,g in pr)
        if c>best[0]:best=(c,f,t,len(pr))
    print(best);T[best[1]]=best[2]
bad=sorted(t['id'] for t in C['ties'] if ap(T[t['a']],t['a_local'])!=ap(T[t['b']],t['b_local']));print(len(bad),len(C['ties']))
R=[(s['id'],ap(T[s['frame']],s['local']),s['squared_range']) for s in S['stations']];det=lambda m:m[0][0]*(m[1][1]*m[2][2]-m[1][2]*m[2][1])-m[0][1]*(m[1][0]*m[2][2]-m[1][2]*m[2][0])+m[0][2]*(m[1][0]*m[2][1]-m[1][1]*m[2][0]);X={}
for q in itertools.combinations(R,4):
    p0,d0=q[0][1:];M=[[2*(p[i]-p0[i]) for i in range(3)] for _,p,_ in q[1:]];h=[sum(z*z for z in p)-e-sum(z*z for z in p0)+d0 for _,p,e in q[1:]];D=det(M)
    if not D:continue
    s=[]
    for i in range(3):
        u=det([[h[r] if c==i else M[r][c] for c in range(3)] for r in range(3)])
        if u%D:break
        s.append(u//D)
    else:
        s=tuple(s)
        if s not in X:X[s]=[r[0] for r in R if sum((x-y)**2 for x,y in zip(s,r[1]))==r[2]]
o=sorted(X,key=lambda k:-len(X[k]));print([(k,len(X[k])) for k in o[:3]])
s=o[0];go(46,[str(v),','.join(map(str,s))+'|'+','.join(bad)+'|'+','.join(sorted(r[0] for r in R if r[0] not in X[s]))])
