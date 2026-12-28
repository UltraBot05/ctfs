from drv import *
import heapq
d=json.load(open('p41.json'))['data'];q=[(0,0,d['start'])];seen=set()
while 1:
    t,m,u=heapq.heappop(q)
    if u==d['finish'] and m.bit_count()>=d['required_distinct']:break
    if (m,u) in seen:continue
    seen.add((m,u))
    for a,b,w,k in d['edges']:
        if a==u:heapq.heappush(q,(t+w,m|1<<k,b))
step(42,[t,m])
