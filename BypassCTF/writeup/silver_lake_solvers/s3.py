from drv import *
import heapq
d=json.load(open('p3.json'))['data'];T=d['tank'];S={int(k):v for k,v in d['stations'].items()}
q=[(0,-T,0,0)];seen=set();best=None
while q:
    t,f,u,v=heapq.heappop(q);f=-f
    if (u,f,v) in seen: continue
    seen.add((u,f,v))
    if u==12:
        if best is None or t==best[0] and f>best[1]: best=[t,f]
        if t>best[0]: break
    if u in S:
        if f<T: heapq.heappush(q,(t+S[u],-f-1,u,v))
        if not v: heapq.heappush(q,(t+1,-T,u,1))
    for a,b,m,c in d['edges']:
        if a==u and c<=f: heapq.heappush(q,(t+m,-(f-c),b,v))
step(4,best)
