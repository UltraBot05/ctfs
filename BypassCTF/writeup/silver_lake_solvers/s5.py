from drv import *
import heapq
d=json.load(open('p5.json'))['data'];E=d['edges'];R={x:1<<i for i,x in enumerate(d['required'])}
q=[(0,0,0,-1)];seen=set()
while q:
    t,u,m,c=heapq.heappop(q)
    if u==17 and m==31: break
    if (u,m,c) in seen: continue
    seen.add((u,m,c))
    for a,b,w,k in E:
        if a==u and k!=c: heapq.heappush(q,(t+w,b,m|R.get(b,0),k))
step(6,t)
