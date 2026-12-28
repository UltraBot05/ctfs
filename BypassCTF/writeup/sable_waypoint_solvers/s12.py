from drv import *
import itertools,numpy as np
a,b=load(12);a=a['observations.json'];b=b['clouds.json'];K=7
pr=[(x[i:i+K],y[i:i+K]) for x,y in a['probes'] for i in range(0,len(x),K)]
sol=[]
def rec(o,perm,m):
    if o==K:sol.append((perm,m));return
    for j in range(K):
        if j in perm:continue
        n=dict(m)
        if all(n.setdefault(x[j],y[o])==y[o] for x,y in pr) and len(set(n.values()))==len(n):rec(o+1,perm+(j,),n)
rec(0,(),{})
print(len(sol))
for perm,m in sol:
    I={v:k for k,v in m.items()};t=a['target'];o=[None]*len(t)
    for i,c in enumerate(t):o[i//K*K+perm[i%K]]=I[c]
    s=''.join(o)
    for q in (s[:a['length']],s[-a['length']:]):
        if hashlib.sha256(q.encode()).hexdigest()==a['answer_sha256']:A1=q
G=np.array(b['global']);GS=set(map(tuple,b['global']));out=[]
for s in sorted(b['scans'],key=lambda s:s['id']):
    P=np.array(s['points']);S=[]
    for ax in itertools.permutations(range(3)):
        for sg in itertools.product((1,-1),repeat=3):
            Q=P[:,ax]*np.array(sg);D=(G[:,None]-Q[None]).reshape(-1,3)
            u,c=np.unique(D,axis=0,return_counts=True)
            for k in np.where(c>=b['matching_points'])[0]:S.append((ax,sg,u[k],c[k]))
    print(s['id'],len(S),S[0][3]);ax,sg,t,_=S[0]
    out.append(s['id']+':'+','.join(map(str,[*ax,*sg,*map(int,t)])))
go(12,[A1,';'.join(out)])
