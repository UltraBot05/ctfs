import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
import struct,base64,zlib,collections
a,b=load(17); card=obs(a,0); N=set()
for o in a['observations'][1:]:
    d=base64.b64decode(o['base64'])
    for rev in 'AB':
        if rev=='A': pt,od,n,c=struct.unpack('<BBHI',d[:8])
        else: c,od,pt,n=struct.unpack('>IBBH',d[:8])
        r=d[8:]
        if len(r)!=n or n%2: continue
        k=(pt^(od*29))&255; r=bytes(x^k for x in r); q=0;out=bytearray(); ok=1
        for i in range(0,n,2):
            ct,v=(r[i],r[i+1]) if rev=='A' else (r[i+1],r[i])
            if not ct: ok=0;break
            for _ in range(ct): q^=v; out.append(q)
        if ok and zlib.crc32(out)==c: N.add((od,pt,c,bytes(out)))
print(len(N)); T=card['blocks']; tc=card['terminal_crc32']
ix=collections.defaultdict(list)
for n in N: ix[n[0],n[2]&255].append(n)
lv=[[n for n in N if n[2]==tc and n[0]==(T-1)%8]]
for i in range(T-2,-1,-1): lv.append(list({m for n in lv[-1] for m in ix[i%8,n[1]] if i or m[1]==0}))
lv=lv[::-1]; print([len(l) for l in lv]); A1=None;cnt=0
def go(i,n,h,acc):
    global A1,cnt
    if A1: return
    h=h.copy(); h.update(n[3]); acc=acc+[n[3]]
    if i==T-1:
        cnt+=1
        if h.hexdigest()==card['archive_sha256']: A1=b''.join(acc)
        return
    for m in lv[i+1]:
        if m[1]==n[2]&255: go(i+1,m,h,acc)
for n in lv[0]: go(0,n,hashlib.sha256(),[])
print(cnt,A1 and A1[:100])
j=obs(b); p=j['modulus']; D=j['degree_each']; e=j['bad_pairs']; rows=[(r['x'],*r['unordered_pair']) for r in j['rows'] if r.get('unordered_pair') and None not in r['unordered_pair']]; print(len(rows))
Sm,b1=bw([(x,(u+v)%p) for x,u,v in rows],D,e,p); Pr,b2=bw([(x,u*v%p) for x,u,v in rows],2*D,e,p); print(sorted(b1)==sorted(b2),len(b1))
mul=lambda a,b:[sum(a[i]*b[k-i] for i in range(len(a)) if 0<=k-i<len(b))%p for k in range(len(a)+len(b)-1)]
Q=[(u-4*v)%p for u,v in zip(mul(Sm,Sm),Pr)]; rt=next(z for z in range(p) if z*z%p==Q[-1]); d=[0]*D+[rt]; i2=pow(2*rt,-1,p)
for k in range(D-1,-1,-1): d[k]=(Q[k+D]-sum(d[i]*d[k+D-i] for i in range(k+1,D)))*i2%p
h2=pow(2,-1,p); f1=[(s+t)*h2%p for s,t in zip(Sm,d)]; f2=[(s-t)*h2%p for s,t in zip(Sm,d)]; assert mul(f1,f2)==Pr
f1,f2=sorted((f1,f2)); J=lambda v:','.join(map(str,v))
finish(17,[A1.decode(),f"{J(f1)}|{J(f2)}|{J(sorted(b1))}"])
