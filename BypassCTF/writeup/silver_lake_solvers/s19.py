from drv import *
from itertools import combinations
I=json.load(open('p19.json'))['data']['intervals']
b=min((sum(I[i][2] for i in s),list(s)) for s in combinations(range(len(I)),5) if len(set().union(*(range(*I[i][:2]) for i in s)))==15)
step(20,list(b))
