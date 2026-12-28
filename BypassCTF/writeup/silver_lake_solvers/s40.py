from drv import *
from itertools import permutations
d=json.load(open('p40.json'))['data'];C,G,Q=d['cost'],d['group'],d['quotas'];n=len(C)
b=min((sum(C[i][j] for i,j in enumerate(p)),p) for p in permutations(range(n)) if [sum(G[i]==G[j]==k for i,j in enumerate(p)) for k in range(3)]==Q)
step(41,[b[0],list(b[1])])
