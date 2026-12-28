from drv import *
import itertools,collections,numpy as np
b,a=load(53);b=b["clouds.json"];a=a["echo-ranges.json"]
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
O1=";".join(out)
D=collections.defaultdict(collections.Counter)
for x,y,v in a['replicates']:D[min(x,y),max(x,y)][v]+=1
d={k:c.most_common(1)[0] for k,c in D.items()};print(min(v[1] for v in d.values()),len(d))
cl=[frozenset([l]) for l in a['leaves']];out=[]
for h in sorted({v[0] for v in d.values()}):
    P=[k for k,v in d.items() if v[0]==h];U=set(sum(P,()));t=[c for c in cl if c&U];assert len(t)==2 and len(P)==len(t[0])*len(t[1]),h
    m=t[0]|t[1];cl=[c for c in cl if c not in t]+[m];out.append(f'{h}:'+','.join(sorted(m)))
print(len(out))
go(53,[O1,";".join(out)])
