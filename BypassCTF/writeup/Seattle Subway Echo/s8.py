import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
import base64,collections,random,zlib
a,b=load(8); j=obs(a); T=j['traces']; random.seed(2); par=lambda v:bin(v).count('1')&1
rows=[]
for o in range(20):
    D=[(x|1<<20,y>>o&1) for x,y in T]
    while 1:
        q=random.sample(D,24); B=[]
        for x,y in q:   # row-reduce with tag
            v=x|y<<21
            for p,w in B:
                if v>>p&1: v^=w
            lo=v&((1<<21)-1)
            if lo:
                p=lo.bit_length()-1; B=[(pp,w^v if w>>p&1 else w) for pp,w in B]+[(p,v)]
            elif v: break
        else:
            if len(B)<21: continue
            m=sum(1<<p for p,w in B if w>>21&1)
            if sum(par(m&x)!=y for x,y in D)<=j['max_faults_per_output_bit']: rows.append(m); break
res=[]
for c in j['capture']:
    s,n=solve_mod([[m>>i&1 for i in range(20)]+[(m>>20&1)^(c>>o&1)] for o,m in enumerate(rows)],2); assert n==0; res.append(sum(v<<i for i,v in enumerate(s)))
A1=','.join(f'{v:05x}' for v in res)
card=obs(b,0); w=obs(b,1)['witnesses']; tab=[0]*95
for q in w: tab[q['index']]=collections.Counter(q['observations']).most_common(1)[0][0]
assert len(set(tab))==95; good={}
for o in b['observations'][2:]:
    d=base64.b64decode(o['base64']); crc=int.from_bytes(d[:4],'big'); n=int.from_bytes(d[4:6],'big'); par_=d[6]; r=d[7:]; t=tab[:]; out=[]
    try:
        for i in range(0,len(r),2):
            assert r[i]
            for _ in range(r[i]): c=t.pop(r[i+1]); t.insert(0,c); out.append(c)
        assert len(out)==n
    except Exception: continue
    nx=sorted(range(n),key=lambda i:out[i])
    for s in range(n):
        i=s;m=[]
        for _ in range(n): i=nx[i]; m.append(out[i])
        if zlib.crc32(bytes(m))==crc: good.setdefault(bytes(m),set()).add((crc,par_)); break
for k,v in sorted(good.items()): print(k,[(hex(c),hex(p)) for c,p in v])
G=collections.defaultdict(list)
for k in good: G[int(k[:2])].append(k)
def rec(i,prev,ch):
    if i==card['parts']: yield ch; return
    for k in G[i]:
        for c,p in good[k]:
            if prev is None or p==prev&255: yield from rec(i+1,c,ch+[k])
ch=[c for c in rec(0,None,[]) if zlib.crc32(c[-1])==card['terminal_crc32']]; print(len(ch))
for c in ch:
    for nm,v in (('full',b''.join(c)),('msg',b''.join(x[3:] for x in c))):
        if hashlib.sha256(v).hexdigest()==card['archive_sha256']: print('sha ok',nm); A2=b''.join(x[3:] for x in c).decode()
finish(8,[A1,A2])
