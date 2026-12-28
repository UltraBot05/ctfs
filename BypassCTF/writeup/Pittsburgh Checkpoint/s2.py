import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
import zlib,random,itertools
random.seed(3); a,b=load(2); j=obs(a)
F={'ADD':lambda a,b:a+b,'SUB':lambda a,b:a-b,'MUL':lambda a,b:a*b,'XOR':lambda a,b:a^b,'ROL':lambda a,b:a<<b%8|a>>(8-b%8),'MIX':lambda a,b:3*a+5*b}
def ev(e,m):
    s=[]
    for t in e:
        if isinstance(t,str): y=s.pop();x=s.pop();s.append(F[m[t]](x,y)&255)
        else: s.append(t)
    return s[0]
r=sorted((sum(ev(c['expression'],m)!=c['result'] for c in j['calibration']),tuple(m.items())) for m in (dict(zip(j['operators'],q)) for q in itertools.permutations(F))); print(r[:2]); m=dict(r[0][1])
t=bytes(ev(e,m) for e in j['program']); print(t,zlib.crc32(t)==j['crc32']); A1=t.decode()+'|'+','.join(f'{k}:{m[k]}' for k in sorted(m))
def nonlinear(j):
    E=j['examples']; prs=list(itertools.combinations(range(8),2)); par=lambda v:v.bit_count()&1
    def mon(x):
        v=1
        for i in range(8): v|=(x>>i&1)<<(i+1)
        for k,(i,q) in enumerate(prs): v|=((x>>i)&(x>>q)&1)<<(9+k)
        return v
    Mn=[mon(x) for x in range(256)]; fs=[]
    for o in range(8):
        D=[(Mn[x],y>>o&1) for x,y in E]; best=(999,)
        for _ in range(4000):
            B={}; random.shuffle(D)
            for x,y in D:
                v=x|y<<37
                for p,w in B.items():
                    if v>>p&1: v^=w
                lo=v&(1<<37)-1
                if not lo: continue
                p=lo.bit_length()-1
                for q in B:
                    if B[q]>>p&1: B[q]^=v
                B[p]=v
                if len(B)==37: break
            m=sum(1<<p for p,w in B.items() if w>>37&1); best=min(best,(sum(par(m&x)!=y for x,y in D),m))
            if best[0]<=12 and _>40: break
        fs.append(best[1]); print(o,best[0],end=' ')
    P=[sum(par(f&Mn[x])<<o for o,f in enumerate(fs)) for x in range(256)]; assert len(set(P))==256
    m=bytes(P.index(c) for c in j['ciphertext']); print(m,zlib.crc32(m)==j['crc32']); return m.decode()+'|'+bytes(P).hex()
if __name__=='__main__': finish(2,[A1,nonlinear(obs(b))])
