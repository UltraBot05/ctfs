from drv import *
from itertools import combinations
d=json.load(open('p36.json'))['data'];W=d['demand'];n=len(W)
D_=[[0]*n for _ in W]
for i,(p,l) in enumerate(zip(d['parent'],d['edge_lengths']),1):
    for j in range(i):D_[i][j]=D_[j][i]=D_[p][j]+l
b=min((sum(w*min(D_[i][j] for j in s) for i,w in enumerate(W)),list(s)) for s in combinations(range(n),3))
step(37,list(b))
