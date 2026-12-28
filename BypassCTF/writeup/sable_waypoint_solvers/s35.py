from drv import *
import itertools,numpy as np
a,b=load(35);a=a['partition.json'];c=b['control-points.json'];s=b['surveys.json']
C=np.array([(0,)+x for x in itertools.combinations(range(1,a['vertices']),a['left_size']-1)],np.int8)
B=np.zeros((len(C),a['vertices']),bool);np.put_along_axis(B,C.astype(int),True,1)
ok=np.ones(len(C),bool)
for q in a['quotas']:ok&=B[:,q['vertices']].sum(1)==q['left_count']
B=B[ok];C=C[ok];w=np.zeros(len(B),int)
for u,v,z in a['edges']:w+=z*(B[:,u]!=B[:,v])
i=w.argmin();A1=f'{w[i]}|'+','.join(map(str,C[i]));print(ok.sum(),A1)
import collections
F={};bad=[]
for f in 'ABC':
    T=[t for t in c['ties'] if t['frame']==f];best=(0,)
    for sw in(0,1):
        for sx,sy in itertools.product((1,-1),repeat=2):
            for k in c['scales']:
                m=lambda l,k=k,sw=sw,sx=sx,sy=sy:(sx*k*l[sw],sy*k*l[1-sw])
                d,n=collections.Counter((t['global'][0]-m(t['local'])[0],t['global'][1]-m(t['local'])[1]) for t in T).most_common(1)[0]
                if n>best[0]:best=(n,m,d)
    n,m,d=best;print(f,len(T),n);g=lambda l,m=m,d=d:(m(l)[0]+d[0],m(l)[1]+d[1]);F[f]=g;bad+=[t['id'] for t in T if g(t['local'])!=tuple(t['global'])]
R=[(r['id'],*F[r['frame']](r['local']),r['square_range']) for r in s['stations']];cnt={}
for (_,x0,y0,d0),(_,x1,y1,d1),(_,x2,y2,d2) in itertools.combinations(R,3):
    a1,b1,c1=2*(x1-x0),2*(y1-y0),x1*x1+y1*y1-d1-x0*x0-y0*y0+d0
    a2,b2,c2=2*(x2-x0),2*(y2-y0),x2*x2+y2*y2-d2-x0*x0-y0*y0+d0
    D=a1*b2-a2*b1
    if not D:continue
    u=c1*b2-c2*b1;v=a1*c2-a2*c1
    if u%D or v%D:continue
    q=(u//D,v//D)
    if q not in cnt:cnt[q]=[r[0] for r in R if (r[1]-q[0])**2+(r[2]-q[1])**2==r[3]]
o=sorted(cnt,key=lambda q:-len(cnt[q]));print([(q,len(cnt[q])) for q in o[:4]])
q=[z for z in o if len(cnt[z])==s['valid_ranges'] and max(map(abs,z))<=s['limit']];assert len(q)==1;q=q[0]
go(35,[A1,f'{q[0]},{q[1]}|'+','.join(sorted(bad))+'|'+','.join(sorted(r[0] for r in R if r[0] not in cnt[q]))])
