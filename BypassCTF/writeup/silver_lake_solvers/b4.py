from a0 import *
from itertools import permutations
import zlib as Z
d=json.load(open('w4.json',encoding='utf-8'))['cases'];e=d[0]['observations'][0]['json']
F={'ADD':lambda a,b:(a+b)%256,'SUB':lambda a,b:(a-b)%256,'MUL':lambda a,b:a*b%256,'XOR':lambda a,b:a^b,
   'ROL':lambda a,b:((a<<(b%8))|(a>>(8-b%8)))&255,'MIX':lambda a,b:(3*a+5*b)%256}
def ev(x,m):
    s=[]
    for t in x:
        if isinstance(t,int):s.append(t)
        else:b=s.pop();a=s.pop();s.append(F[m[t]](a,b))
    return s[0]
ok=[]
for p in permutations(F):
    m=dict(zip(e['operators'],p))
    if sum(ev(c['expression'],m)!=c['result'] for c in e['calibration'])==e['faults']:ok.append(m)
print(len(ok))
m=ok[0];msg=bytes(ev(x,m) for x in e['program']);print(msg,Z.crc32(msg)==e['crc32'])
a1=msg.decode()+'|'+','.join(f'{k}:{m[k]}' for k in sorted(m));print(a1)
k=d[1]['observations'][0]['json'];g=[0]*64
for c,v in k['givens']:g[c]=v
cage={c:q for q in k['cages'] for c in q['cells']}
def okc(q):
    v=[g[c] for c in q['cells']];s=sum(v)
    return s==q['sum'] if all(v) else s+sum(1 for x in v if not x)<=q['sum']
def rec(i):
    if i==64:return True
    if g[i]:return rec(i+1)
    r,c=divmod(i,8)
    for v in range(1,9):
        if any(g[r*8+j]==v for j in range(8)) or any(g[j*8+c]==v for j in range(8)):continue
        g[i]=v
        if okc(cage[i]) and rec(i+1):return True
        g[i]=0
    return False
# givens must be row/col consistent; rec() skips filled
print(rec(0));a2=''.join(map(str,g));print(a2)
go(5,[a1,a2])
