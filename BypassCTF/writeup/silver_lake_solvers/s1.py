from drv import *
from collections import defaultdict
print([(r['number'],len(r['ciphertext'])//2) for r in D['remaining_dockets']])
g=D['first_docket']['data']['grid'];N=len(g);M=len(g[0])
st={(0,0):(g[0][0],1)}
for d in range(1,N+M-1):
    ns={}
    for (a,b),(v,c) in st.items():
        for x in((a,d-a),(a+1,d-1-a)):
            for y in((b,d-b),(b+1,d-1-b)):
                if any(p[0]>=N or p[1]>=M or g[p[0]][p[1]] is None for p in(x,y)):continue
                if x==y and d!=N+M-2: continue
                w=v+g[x[0]][x[1]]+(g[y[0]][y[1]] if x!=y else 0)
                o=ns.get((x[0],y[0]),(-1,0))
                ns[(x[0],y[0])]=(w,c) if w>o[0] else (w,o[1]+c) if w==o[0] else o
    st=ns
v,c=st[(N-1,N-1)]
step(2,[v,c%(10**9+7)])
