import json,itertools,hashlib,hmac
from fractions import Fraction as Fr
D=json.loads(open('stage1.bin','rb').read());F=json.load(open('F.json'))
def poly(g,roots,k):
    c=[g]
    for r in roots: c=[(-r*c[i] if i<len(c) else 0)+(k*c[i-1] if i else 0) for i in range(len(c)+1)]
    return c
def area(g,roots):
    c=poly(g,roots,1);I=lambda x:sum(Fr(v*x**(i+1),i+1) for i,v in enumerate(c))
    a=12*sum(abs(I(q)-I(p)) for p,q in zip(roots,roots[1:]));assert a.denominator==1;return int(a)
E=[]
for b,(mode,rq,cs) in enumerate(F):
    ranges=[range(1,5),range(12,16)] if mode=='Q' else [range(1,5),range(5,12),range(12,16)]
    reg={}
    for g in (range(3,10) if mode=='Q' else range(1,4)):
        for r in itertools.product(*ranges): reg[tuple(poly(g,r,16))]=(g,r)
    es=[]
    for i,j in itertools.combinations(range(8),2):
        d=tuple(a-c for a,c in zip(cs[i],cs[j]));m=reg.get(d) or reg.get(tuple(-v for v in d))
        if m:
            g,r=m;tag=g-3 if mode=='Q' else r[1]-5;lo,hi=sorted([cs[i],cs[j]])
            es.append([b,mode,rq,lo,hi,r[0]-1,r[-1]-12,tag,g,area(g,r)])
    assert len(es)==4,(b,len(es));E.append(es)
def w(e): return e[9],(e[0]+1)*(e[9]+19*e[7]+7*e[8]+11*e[5]+13*e[6])
def walk(banks,start):
    st=[(start,0,0,())]
    for b in banks:
        st=[(e[6],(a+w(e)[0])%65521,(c+w(e)[1])%65519,p+(e,)) for n,a,c,p in st for e in E[b] if e[5]==n]
    return st
L={}
for mid,a,c,p in walk(range(12),2): L.setdefault((mid,a,c),[]).append(p)
sols=[]
for m in range(4):
    for end,a,c,p in walk(range(12,24),m):
        if end==1:
            for q in L.get((m,(18769-a)%65521,(31463-c)%65519),[]): sols.append(list(q+p))
print('solutions',len(sols))
def dec(mat,ct):
    key=hashlib.sha256(json.dumps(mat,separators=(',',':')).encode()).digest()
    ks=b''.join(hmac.new(key,i.to_bytes(4,'big'),'sha256').digest() for i in range(len(ct)//32+1))
    return bytes(a^k for a,k in zip(ct,ks))
A=D['sealed_audit'];print({k:(v if k!='ciphertext_hex' else len(v)) for k,v in A.items()})
o=dec(sols[0],bytes.fromhex(A['ciphertext_hex']));print(hashlib.sha256(o).hexdigest())
open('audit.json','wb').write(o);print(o[:3000])

A=json.loads(o);V=[sorted(f[2]) for f in F]
def pr(c,x,m): d=len(c)-1;return sum(v*x**k*16**(d-k) for k,v in enumerate(c))%m
ops={'sum':lambda x,y:x+y,'difference':lambda x,y:x-y,'product':lambda x,y:x*y,'sum_twice':lambda x,y:x+2*y}
rows=A['rows'];st={():(0,())}
for b in range(24):
    mine=[r for r in rows if max(r['left_bank'],r['right_bank'])==b];new={}
    for key,(cost,seq) in st.items():
        for i in range(8):
            s=seq+(i,);c=cost
            for r in mine:
                l=pr(V[r['left_bank']][s[r['left_bank']]],r['left_point'],r['modulus']);rr=pr(V[r['right_bank']][s[r['right_bank']]],r['right_point'],r['modulus'])
                c+=r['weight']*(ops[r['operation']](l,rr)%r['modulus']!=r['observed'])
            k=s[-2:]
            if k not in new or (c,s)<new[k]: new[k]=(c,s)
    st=new
cost,seq=min(st.values());print('min',cost,seq)
T=[]
for b,i in enumerate(seq):
    v=V[b][i];es=[e for e in E[b] if v in (e[3],e[4])];assert len(es)==1,(b,len(es));e=es[0]
    T.append([b,e[1],e[2],v,e[4] if e[3]==v else e[3]]+e[5:])
P=A['sealed_polarity_ledger'];o2=dec(T,bytes.fromhex(P['ciphertext_hex']))
print({k:v for k,v in P.items() if k!='ciphertext_hex'},hashlib.sha256(o2).hexdigest());open('pol.json','wb').write(o2);print(o2.decode())
