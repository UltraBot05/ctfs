import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
import zlib,collections
a,b=load(15); j=obs(a); p=257; best=(-1,)
def enc(a,b,s,x):
    o=[]
    for v in x: y=(a*v+b+s)%p; s=(3*s+5*v+y)%p; o.append(y)
    return o
pr=j['probes']; cc=collections.Counter()
for i in range(len(pr)):
    for k in range(i):
        u,v=pr[i],pr[k]; d=u[0][0]-v[0][0]
        if d%p: A=(u[1][0]-v[1][0])*pow(d,-1,p)%p; cc[A,(u[1][0]-A*u[0][0])%p]+=1
print(cc.most_common(2)); A,c=cc.most_common(1)[0][0]
best=sorted(((sum(enc(A,c-s,s,x)==y for x,y in pr),s) for s in range(1,p)),reverse=True)[:2]; print(best); s=best[0][1]; B=(c-s)%p; m=[]; q=s
for y in j['target']: x=(y-B-q)*pow(A,-1,p)%p; q=(3*q+5*x+y)%p; m.append(x)
A1=bytes(m).rstrip(b'\0').decode(); print(A1)
cap=obs(b,0); K=obs(b,1)
def ham(n):
    d=[n>>3&1,n>>2&1,n>>1&1,n&1]; w=[0]*8; w[3],w[5],w[6],w[7]=d; w[1]=w[3]^w[5]^w[7]; w[2]=w[3]^w[6]^w[7]; w[4]=w[5]^w[6]^w[7]; return w[1:]
T=[(ham(n),o) for n,o in K['training']]; mp=[]
for o in range(7):
    r=sorted((sum(w[i]^z!=x[o] for w,x in T),i,z) for i in range(7) for z in (0,1)); print(r[:2]); mp.append(r[0][1:])
W=cap['word_count']; tg={t['tag']:t['actual_plane'] for t in K['plane_tags']}; pl={tg[t]:cap['bits'][k*W:(k+1)*W] for k,t in enumerate(cap['planes'])}; nb=[]
for n in range(W):
    w=[0]*8
    for o,(i,z) in enumerate(mp): w[i+1]=int(pl[o][n])^z
    s=0
    for i in range(1,8): s^=i*w[i]
    if s: w[s]^=1
    nb.append(w[3]<<3|w[5]<<2|w[6]<<1|w[7])
d=bytes(u<<4|v for u,v in zip(nb[::2],nb[1::2])); print(d,zlib.crc32(d[:-4])==int.from_bytes(d[-4:],'big'))
finish(15,[A1,d[:-4].decode()+'|'+','.join(str(i) for i,z in mp)+'|'+''.join(str(z) for i,z in mp)])
