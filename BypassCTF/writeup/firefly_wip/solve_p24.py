import struct, json, hashlib, random
raw=open('rec12.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
ns=recs[1]['observations'][0]['json']
P=ns['p']; shares=ns['shares']; TSHA=ns['answer_sha256']
K=12  # degree 11 -> 12 coeffs
def invm(a): return pow(a%P,P-2,P)
# recover x for each share
f1={(x*x+17*x+9)%P:x for x in range(1,101)}
f2={(pow(x,3,P)+3*x)%P:x for x in range(1,101)}
pts=[]
for a,b,c in shares:
    x=f1.get(a); x2=f2.get(b)
    assert x is not None and x==x2,(a,b,x,x2)
    pts.append((x,c%P))
def solve(sub):  # K points -> coeffs
    A=[[pow(x,j,P) for j in range(K)]+[y] for x,y in sub]
    for c in range(K):
        piv=next((r for r in range(c,K) if A[r][c]%P),None)
        if piv is None: return None
        A[c],A[piv]=A[piv],A[c]; iv=invm(A[c][c]); A[c]=[(v*iv)%P for v in A[c]]
        for r in range(K):
            if r!=c and A[r][c]:
                f=A[r][c]; A[r]=[(A[r][k]-f*A[c][k])%P for k in range(K+1)]
    return [A[r][K] for r in range(K)]
def evalp(co,x):
    r=0
    for c in reversed(co): r=(r*x+c)%P
    return r
random.seed(1); best=None
for _ in range(3000):
    sub=random.sample(pts,K); co=solve(sub)
    if co is None: continue
    cons=sum(1 for x,y in pts if evalp(co,x)==y)
    if best is None or cons>best[0]: best=(cons,co)
    if best[0]>=91: break
cons,co=best
print('consensus',cons,'/',len(pts))
assert cons>=len(pts)-9
ans=','.join(str(c) for c in co)
print('sha ok',hashlib.sha256(ans.encode()).hexdigest()==TSHA)
assert hashlib.sha256(ans.encode()).hexdigest()==TSHA
open('ans24.txt','w').write(ans); print('ANSWER',ans)
