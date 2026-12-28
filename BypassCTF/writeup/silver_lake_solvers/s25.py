from drv import *
d=json.load(open('p25.json'))['data'];n=d['nodes'];F=(1<<n)-1
S={(1,0,0):(0,[0])}
for _ in range(n):
    N={}
    for (m,u,k),(c,r) in S.items():
        for a,b,w,q in d['edges']:
            if a!=u or (m!=F and m>>b&1) or (m==F and b!=0):continue
            s=(m|1<<b,b,k+q);z=(c+w,r+[b])
            if k+q<=d['marked'] and (s not in N or z<N[s]):N[s]=z
    S=N
step(26,list(S[F,0,d['marked']]))
