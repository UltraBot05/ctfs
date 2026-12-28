import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
import heapq
a,b=load(16); j=obs(a); G=j['rows']; pos={c:(r,k) for r,w in enumerate(G) for k,c in enumerate(w) if c in 'SX'}
MV={'D':(1,0),'L':(0,-1),'R':(0,1),'U':(-1,0)}
def enter(st,ch):
    # state = (r,c,keys,bits); keys per letter: 0 none, 1 held, 2 door open. returns (state, cost, timed gate)
    r,c,K,B=st; r+=MV[ch][0];c+=MV[ch][1]; t=G[r][c]
    if t=='#': return
    if t=='!' and B!=15: return
    if t=='%' and B&5!=5: return
    if t=='X' and (B!=15 or K!=(2,2,2)): return
    if t in 'abc':
        i='abc'.index(t)
        if K[i]==0: K=K[:i]+(1,)+K[i+1:]
    if t in 'ABC':
        i='ABC'.index(t)
        if K[i]==0: return
        K=K[:i]+(2,)+K[i+1:]
    if t in '1234': B^=1<<int(t)-1
    return (r,c,K,B),3 if t=='~' else 1,t=='?'
S0=(*pos['S'],(0,0,0),0); d={S0:0}; pq=[(0,S0)]; rev=collections.defaultdict(list); best=None
while pq:
    t,s=heapq.heappop(pq)
    if t>d[s]: continue
    if s[:2]==pos['X']: best=min(best or t,t); continue
    for ch in MV:
        e=enter(s,ch)
        if not e: continue
        n,c,g=e; u=t+c; rev[n].append((s,c,g))
        while g and u%5>1: u+=1
        if u<=j['time_limit'] and u<d.get(n,10**9): d[n]=u; heapq.heappush(pq,(u,n))
print('states',len(d),'time',best)
# waiting is always allowed, so "can still finish by `best`" is just a latest-time bound per state
goal=(*pos['X'],(2,2,2),15); L={goal:best}; pq=[(-best,goal)]
while pq:
    t,n=heapq.heappop(pq); t=-t
    if t<L[n]: continue
    for s,c,g in rev[n]:
        u=t
        while g and u%5>1: u-=1
        u-=c
        if u>=d[s] and u>L.get(s,-1): L[s]=u; heapq.heappush(pq,(-u,s))
s=S0;t=0;p=''
while s!=goal:
    for ch in 'DLRUW':
        if ch=='W': n,u,g=s,t+1,False
        else:
            e=enter(s,ch)
            if not e: continue
            n,c,g=e;u=t+c
        if (g and u%5>1) or u>L.get(n,-1): continue
        s,t=n,u;p+=ch;break
    else: raise SystemExit('stuck')
assert t==best; A1=f'{best}|{p}'
j=obs(b)
def st(s,m,x,inv):
    a,b,c=x
    if s[b]%m<s[c]%m: s[a]=(s[a]-s[b] if inv else s[a]+s[b])&255
    else: s[a]^=s[c]
m=opfit(j['probes'],st,[3,5,7,11]); finish(16,[A1,bytes(unwind(j['program'],m,st,j['terminal'])).hex()])
