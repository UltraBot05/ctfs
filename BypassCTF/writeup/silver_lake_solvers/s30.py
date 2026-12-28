from drv import *
from itertools import combinations
d=json.load(open('p30.json'))['data'];P,W=d['parent'],d['weights']
v,m=min((-sum(W[i] for i in s),sum(1<<i for i in s)) for s in combinations(range(len(W)),d['k']) if not any(i and P[i-1] in s for i in s))
step(31,[-v,m])
