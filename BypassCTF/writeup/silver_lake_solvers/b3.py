from a0 import *
from functools import lru_cache
import sys;sys.setrecursionlimit(10000)
d=json.load(open('w3.json',encoding='utf-8'))['cases'];a=d[0]['observations'][0]['json']
X,Y,S,De,In=a['first'],a['second'],a['substitution'],a['deletion'],a['insertion']
@lru_cache(None)
def h(i,j):
    if i==len(X) and j==len(Y):return 0
    o=[]
    if i<len(X):o.append(De[X[i]]+h(i+1,j))
    if j<len(Y):o.append(In[Y[j]]+h(i,j+1))
    if i<len(X) and j<len(Y):o.append(S[X[i]][Y[j]]+h(i+1,j+1))
    return min(o)
i=j=0;s=''
while (i,j)!=(len(X),len(Y)):
    for op,di,dj,c in (('D',1,0,lambda:De[X[i]]),('I',0,1,lambda:In[Y[j]]),('M',1,1,lambda:S[X[i]][Y[j]])):
        if i+di<=len(X) and j+dj<=len(Y) and c()+h(i+di,j+dj)==h(i,j):s+=op;i+=di;j+=dj;break
a1=f"{h(0,0)}|{s}";print(a1)
p=d[1]['observations'][0]['json'];Dm,Pm,Im=p['distance'],p['placement'],p['interaction'];n=11
best=[10**9,None]
def rec(k,asg,used,c):
    if c>=best[0]:return
    if k==n:best[:]=[c,asg[:]];return
    lb=c
    for r in range(k,n):
        lb+=min((Pm[r][s]+sum(Im[r][q]*Dm[s][asg[q]] for q in range(k)) for s in range(n) if not used>>s&1 and Pm[r][s] is not None),default=10**9)
    if lb>=best[0]:return
    for s in sorted(range(n),key=lambda s:Pm[k][s] if Pm[k][s] is not None else 1e9):
        if used>>s&1 or Pm[k][s] is None:continue
        asg.append(s);rec(k+1,asg,used|1<<s,c+Pm[k][s]+sum(Im[k][q]*Dm[s][asg[q]] for q in range(k)));asg.pop()
rec(0,[],0,0)
a2=f"{','.join(map(str,best[1]))}|{best[0]}";print(a2)
go(4,[a1,a2])
