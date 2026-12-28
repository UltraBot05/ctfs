import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
import zlib
a,b=load(14); L=obs(a,0); I=obs(a,1); X=[(e['gloss'],e['encoded']) for e in L['examples']]; C={}
ch=1
while ch:
    ch=0
    for g,e in X:
        ok=[set(),set(),set()]
        for i in range(2,5):
            for k in range(i+2,i+5):
                if not 2<=len(e)-k<=4: continue
                w=(e[:i],e[i:k],e[k:])
                if all(c not in C or v in C[c] for c,v in zip(g,w)) and all((g[x]==g[y])==(w[x]==w[y]) for x,y in((0,1),(0,2),(1,2))):
                    for z in range(3): ok[z].add(w[z])
        for c,o in zip(g,ok):
            n=o&C.get(c,o)
            if n!=C.get(c): C[c]=n; ch=1
print({c:v for c,v in C.items() if len(v)!=1},len(C)); D={c:next(iter(v)) for c,v in C.items()}; inv={v:c for c,v in D.items()}
m='';s=I['encoded'];i=0
while i<len(s):
    k=next(k for k in (2,3,4) if s[i:i+k] in inv); m+=inv[s[i:i+k]]; i+=k
print(len(m)==I['symbol_count'],zlib.crc32(m.encode())==I['crc32']); A1=m+'|'+','.join(D[c] for c in L['symbols'])
E=obs(b,0);K=obs(b,1); par=lambda v:bin(v).count('1')&1; xs=[]; ys=[]
for t in K['training']:
    h=0
    for n,c in enumerate(t['input']): x=h<<1|int(c); h=x&15; xs.append(x); ys.append(t['output'][3*n:3*n+3])
mk=[]
for c in range(3):
    r=sorted((sum(par(x&q)^z!=int(y[c]) for x,y in zip(xs,ys)),q,z) for q in range(1,32) for z in (0,1)); print(len(xs),r[:2]); mk.append(r[0][1:])
e=E['encoded']; st={0:(0,'')}
for n in range(0,len(e),3):
    ns={}
    for h,(c,p) in st.items():
        for q in (0,1):
            x=h<<1|q; d=c+sum((par(x&m)^z)!=int(y) for (m,z),y in zip(mk,e[n:n+3])); k=x&15
            if k not in ns or d<ns[k][0]: ns[k]=(d,p+str(q))
    st=ns
c,p=st[0]; p=p[:-E['tail_bits']]; d=int(p,2).to_bytes(len(p)//8,'big'); print(c,d,len(d),zlib.crc32(d[:-4])==int.from_bytes(d[-4:],'big'))
A2=d[:-4].decode()+'|'+','.join(str(m) for m,z in mk)+'|'+''.join(str(z) for m,z in mk)
finish(14,[A1,A2])
