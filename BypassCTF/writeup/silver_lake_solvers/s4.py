from drv import *
import heapq
E=json.load(open('p4.json'))['data']['edges']
q=[(31,0,0)];seen=set()
while q:
    t,v,u=heapq.heappop(q)
    if u==14: break
    if (u,v) in seen: continue
    seen.add((u,v))
    for a,b,d,p,m in E:
        if a==u:
            heapq.heappush(q,(t+(p-t)%m+d,v,b))
            if not v: heapq.heappush(q,(t+d,1,b))
step(5,[t,v])
