import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
import zlib,collections
a,b=load(5); j=obs(a); p=j['p']; pts=[]
for u,v,y in j['shares']:
    x=[x for x in range(1,101) if (x*x+17*x+9)%p==u or (x**3+3*x)%p==v]; assert len(x)==1,(u,v,x); pts.append((x[0],y))
q,bad=bw(pts,11,9,p); print(len(q),bad); A1=','.join(map(str,q))
C=obs(b,0); R=obs(b,1); St=C['states']; I=C['input_symbols']; O={}
for t in C['traces']: assert O.setdefault((t['start'],t['inputs'][0]),t['outputs'][0])==t['outputs'][0]
print(len(O)); sc=collections.defaultdict(collections.Counter)
for t in C['traces']:
    for n in St: sc[t['start'],t['inputs'][0]][n]+=O[n,t['inputs'][1]]==t['outputs'][1]
T={k:v.most_common(1)[0][0] for k,v in sc.items()}
print(len(T),min(v.most_common(2)[0][1]-v.most_common(2)[1][1] for v in sc.values()))
bad=w=0
for t in C['traces']:
    s=t['start']
    for k,i in enumerate(t['inputs']):
        if O[s,i]!=t['outputs'][k]: bad+=k!=1; w+=k==1
        s=T[s,i]
    bad+=s!=t['end']
print('hard violations',bad,'wrong seconds',w)
s=R['initial'];m=''
for o in R['encoded']:
    i=next(i for i in I if O[s,i]==o); m+=i; s=T[s,i]
print(m,s==R['terminal'],zlib.crc32(m.encode())==R['crc32'])
h=hashlib.sha256('\n'.join(f'{s},{i},{O[s,i]},{T[s,i]}' for s in St for i in I).encode()).hexdigest()
finish(5,[A1,m+'|'+h])
