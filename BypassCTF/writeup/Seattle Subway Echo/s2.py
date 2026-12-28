import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
import random,zlib,itertools,collections
a,b=load(2); C=obs(a,0); cap=obs(a,1); p=C['modulus']
P=collections.Counter(tuple(l['canonical'].index(v) for v in l['exported']) for l in C['channel_labels']).most_common(); print(P); P=P[0][0]
def canon(e):
    c=[0]*6
    for i,q in enumerate(P): c[q]=e[i]
    return c
sm=[(s['id'],s['stimulus'],canon(s['exported'])) for s in C['samples']]; print(len(sm))
random.seed(1)
while 1:
    q=random.sample(sm,7); T=[]
    for o in range(6):
        s,n=solve_mod([x+[1,y[o]] for _,x,y in q],p)
        if n!=0: break
        T.append(s)
    else:
        f=lambda x:[sum(u*v for u,v in zip(t,x+[1]))%p for t in T]
        bad=[i for i,x,y in sm if f(x)!=y]
        if len(bad)<=9: break
print(bad)
pt=[];pv=cap['initial_feedback']
for e in cap['blocks']:
    y=canon(e); s,n=solve_mod([t[:6]+[(y[o]-t[6])%p] for o,t in enumerate(T)],p); pt+=[(u-v)%p for u,v in zip(s,pv)]; pv=y
m=''.join(cap['alphabet'][v] for v in pt); print(m,len(m))
for k in range(12):
    if zlib.crc32(m[:len(m)-k].encode())==cap['crc32']: m=m[:len(m)-k]; print('crc ok',k); break
else: print('CRC FAIL')
A1=m+'|'+','.join(sorted(bad))
j=obs(b); tb=[int(c) for c in j['transmitted_bits']]; L=len(tb); idx=[i for l in range(4) for i in range(l,L,4)]
miss=sorted(k for k,v in j['partial_lengths'].items() if v is None); sols=[]
bs=[[(s,l) for l in j['burst_lengths'] for s in range(u,v-l+1)] for u,v in j['burst_windows']]
for pm in set(itertools.permutations(j['erased_length_multiset'])):
    ln={**j['partial_lengths'],**dict(zip(miss,pm))}; code={};c=0;pl=0
    for l,ch in sorted((l,ch) for ch,l in ln.items()):
        c<<=l-pl; code[(l,c)]=ch; c+=1; pl=l
    for x in bs[0]:
        for y in bs[1]:
            t=tb[:]
            for s,l in (x,y):
                for i in range(s,s+l): t[i]^=1
            o=[0]*L
            for v,i in zip(t,idx): o[i]=v
            r=[];c=l=0
            for v in o:
                c=c*2+v;l+=1
                if (l,c) in code: r.append(code[l,c]);c=l=0
            if l==0 and len(r)==j['plaintext_length'] and zlib.crc32(''.join(r).encode())==j['crc32']: sols.append((''.join(r),x,y,pm))
print(sols); r,x,y,pm=sols[0]; assert len(sols)==1
A2=f"{r}|{x[0]}:{x[1]},{y[0]}:{y[1]}|"+','.join(f'{c}:{l}' for c,l in zip(miss,pm))
finish(2,[A1,A2])
