from drv import *
import itertools,collections,base64
a,b=load(3);a=a['observations.json'];b2=b['card.json']
S=[(0,1)]
for p,s,q,x,y,t2,t3 in a['rows']:
    c=[v for v in range(p) if (v*v-s*v+q)%p==0 and (x*v*v+y*v-t2)%p==0 and (v**3+3*v+5-t3)%p==0]
    print(p,c)
    S=[((r+m*((v-r)*pow(m,-1,p)%p)),m*p) for r,m in S for v in c]
S=[r for r,m in S if r<2**105];print(S)
V=[r for r in S if hashlib.sha256(str(r).encode()).hexdigest()==a['answer_sha256']]
C=[(bytes.fromhex(x),bytes.fromhex(y)) for x,y in b2['calibration']]
L=[base64.b64decode(b[f'lanes/{i}.bin']['base64']) for i in range(8)]
M=[]
for j in range(8):
    M.append(max((collections.Counter(x[i]^y[j] for x,y in C).most_common(1)[0][::-1]+(i,) for i in range(8))))
print(M)
o=bytearray(8*len(L[0]))
for j,(n,m,i) in enumerate(M):
    for r,z in enumerate(L[j]):o[8*r+i]=z^m
o=bytes(o[:b2['size']]);print(hashlib.sha256(o).hexdigest()==b2['archive_sha256'],o[:600])
go(3,[str(V[0]),o[256:304].decode()])
