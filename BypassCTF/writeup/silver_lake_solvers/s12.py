from drv import *
from itertools import combinations
d=json.load(open('p12.json'))['data']
F=[x for x in range(16) if x not in d['side_a']+d['side_b']]
b=min((sum(w for u,v,w in d['edges'] if (u in S)!=(v in S)),sorted(S)) for c in combinations(F,8-len(d['side_a'])) for S in [set(c)|set(d['side_a'])])
step(13,list(b))
