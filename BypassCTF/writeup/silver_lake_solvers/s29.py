from drv import *
import heapq
d=json.load(open('p29.json'))['data'];q=[(0,0,0,0)];seen=set();Z=d['portals']
while 1:
    t,f,p,u=heapq.heappop(q)
    if u==d['nodes']-1:break
    if (f,p,u) in seen:continue
    seen.add((f,p,u))
    for a,b,w,c in d['edges']:
        if a==u and f+c<=d['fuel_budget']:heapq.heappush(q,(t+w,f+c,p,b))
    if not p and u in Z:
        for b in Z:
            if b!=u:heapq.heappush(q,(t+3,f,1,b))
step(30,[t,f,p])
