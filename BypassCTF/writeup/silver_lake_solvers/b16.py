from a0 import *
from functools import lru_cache
import heapq,sys;sys.setrecursionlimit(10000)
d=json.load(open('w16.json',encoding='utf-8'))['cases'];g=d[0]['observations'][0]['json'];n=g['vertices'];W=g['diagonal_cost']
isd=lambda i,j:not(j-i==1 or (i==0 and j==n-1))
@lru_cache(None)
def f(i,j):
    if j-i<2:return (0,())
    best=None
    for k in range(i+1,j):
        a,b=f(i,k),f(k,j);dg=[x for x in ((i,k),(k,j)) if isd(*x)]
        z=(a[0]+b[0]+sum(W[x][y] for x,y in dg),tuple(sorted(a[1]+b[1]+tuple(dg))))
        if best is None or z<best:best=z
    return best
c,dg=f(0,n-1);assert len(dg)==n-3
a1=f"{c}|"+','.join(f"{x}-{y}" for x,y in dg);print(a1[:200])
G=d[1]['observations'][0]['json'];M=G['rows'];T=G['time_limit']
S=next((r,k) for r,row in enumerate(M) for k,ch in enumerate(row) if ch=='S')
mv={'D':(1,0),'L':(0,-1),'R':(0,1),'U':(-1,0),'W':(0,0)}
q=[(0,'',S,0,0,0)];seen=set();ans=None
while q:
    t,s,(r,k),pk,op,bt=heapq.heappop(q)
    if M[r][k]=='X':ans=(t,s);break
    key=(r,k,pk,op,bt,t%5)
    if key in seen:continue
    seen.add(key)
    for m,(dr,dk) in mv.items():
        if m=='W':
            if t+1<=T:heapq.heappush(q,(t+1,s+m,(r,k),pk,op,bt))
            continue
        nr,nk=r+dr,k+dk;ch=M[nr][nk]
        if ch=='#':continue
        nt=t+(3 if ch=='~' else 1)
        if nt>T:continue
        npk,nop,nbt=pk,op,bt
        if ch in 'abc':npk|=1<<'abc'.index(ch)
        if ch in 'ABC':
            b=1<<'ABC'.index(ch)
            if not op&b:
                if not (pk&b):continue  # key held = picked and not yet used (each door uses its own key)
                nop|=b
        if ch in '1234':nbt^=1<<int(ch)-1
        if ch=='!' and bt!=15:continue
        if ch=='%' and (bt&5)!=5:continue
        if ch=='?' and nt%5 not in(0,1):continue
        if ch=='X' and not(pk==7 and op==7 and bt==15):continue
        heapq.heappush(q,(nt,s+m,(nr,nk),npk,nop,nbt))
print(ans);a2=f"{ans[0]}|{ans[1]}"
go(17,[a1,a2])
