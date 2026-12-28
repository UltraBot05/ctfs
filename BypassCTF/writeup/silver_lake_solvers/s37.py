from drv import *
from collections import Counter
g=json.load(open('p37.json'))['data']['grid'];N,M=len(g),len(g[0])
def go(i,j,l,s):
    if (i,j)==(N-1,M-1):C[s]+=1;return
    for q,(a,b) in enumerate(((i+1,j),(i,j+1))):
        if a<N and b<M and l!=(q,q):go(a,b,(l[1],q),s+g[a][b])
C=Counter();go(0,0,(-1,-1),g[0][0]);step(38,list(max(C.items())))
