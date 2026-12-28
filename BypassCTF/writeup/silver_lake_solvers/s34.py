from drv import *
d=json.load(open('p34.json'))['data'];W=d['weights'];N,M=len(W),len(W[0]);K=d['dominoes'];X={tuple(x) for x in d['blocked']}
S={(0,0):(0,1)} # bit0 = current cell used, bit t = cell +t
for i in range(N):
    for j in range(M):
        n={}
        def add(k,v,c):
            o=n.get(k,(-1,0));n[k]=(v,c) if v>o[0] else (v,c+o[1]) if v==o[0] else o
        for (m,q),(v,c) in S.items():
            add((m>>1,q),v,c)
            if m&1 or (i,j) in X or q==K:continue
            if j+1<M and not m&2 and (i,j+1) not in X:add(((m|2)>>1,q+1),v+W[i][j]+W[i][j+1],c)
            if i+1<N and (i+1,j) not in X:add(((m|1<<M)>>1,q+1),v+W[i][j]+W[i+1][j],c)
        S=n
v,c=S[0,K];step(35,[v,c%(10**9+7)])
