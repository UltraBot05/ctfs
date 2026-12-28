from drv import *
import heapq
d=json.load(open('p10.json'))['data'];q=[(0,[],d['initial'])];seen=set()
while 1:
    c,s,a=heapq.heappop(q)
    if a==sorted(a):break
    if tuple(a) in seen:continue
    seen.add(tuple(a))
    for i,w in enumerate(d['position_cost']):
        b=a[:];b[i],b[i+1]=b[i+1],b[i]
        heapq.heappush(q,(c+w+d['penalty'][a[i]][a[i+1]],s+[i],b))
step(11,[c,s])
