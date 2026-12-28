import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
import random,zlib
from fractions import Fraction as F
a,b=load(3); C=obs(a,0); cap=obs(a,1); p=2**61-1; T=C['trials']; random.seed(1)
while 1:
    q=random.sample(T,10); s,n=solve_mod([x+[1,y%p] for x,y in q],p)
    if n!=0: continue
    s=[v-p if v>p//2 else v for v in s]
    bad=[i for i,(x,y) in enumerate(T) if sum(u*v for u,v in zip(s,x+[1]))!=y]
    if len(bad)<=9: break
print(s,bad); sols=[]
Y=cap['samples'];n=len(Y)
for r in range(n):
    h=cap['history_oldest_first'][:]
    for y in Y[r:]+Y[:r]:
        v=y-s[9]-sum(s[k]*h[-k] for k in range(1,9))
        if not 0<=v<256: break
        h.append(v)
    else:
        m=bytes(h[8:])
        if zlib.crc32(m)==cap['message_crc32']: sols.append((r,m))
print(sols); A1=sols[0][1].decode()+'|'+','.join(map(str,s))
j=obs(b); W=j['weights'];al=j['alphabet'];tot=sum(W); v=F(int(j['tag_hex'],16),2**j['denominator_power']); o=''
for _ in range(j['length']):
    v*=tot;c=0
    for ch,w in zip(al,W):
        if v<c+w: break
        c+=w
    o+=ch; v=(v-c)/w
print(o,zlib.crc32(o.encode())==j['crc32']); finish(3,[A1,o])
