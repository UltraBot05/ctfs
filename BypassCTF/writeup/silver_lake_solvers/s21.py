from drv import *
d=json.load(open('p21.json'))['data'];g=d['grid'];N,M=len(g),len(g[0]);S={(0,0,-1,0):(g[0][0],1)}
for _ in range(N+M-2):
    n={}
    for (i,j,k,t),(v,c) in S.items():
        for q,(a,b) in enumerate(((i+1,j),(i,j+1))):
            if a<N and b<M and g[a][b] is not None:
                s=(a,b,q,t+(k>=0 and k!=q));w=v+g[a][b];o=n.get(s,(-1,0))
                n[s]=(w,c) if w>o[0] else (w,c+o[1]) if w==o[0] else o
    S=n
z=[v for s,v in S.items() if s[3]==d['turns']];m=max(z)[0]
step(22,[m,sum(c for v,c in z if v==m)])
