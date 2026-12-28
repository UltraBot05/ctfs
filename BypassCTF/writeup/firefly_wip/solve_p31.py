import struct, json, random
raw=open('rec16.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
pc=recs[0]['observations'][0]['json']
P=pc['modulus']; DEG=pc['degree_each']; rows=pc['rows']
def inv(a): return pow(a%P,P-2,P)
def tonelli(n):
    n%=P
    if n==0: return 0
    if pow(n,(P-1)//2,P)!=1: return None
    q=P-1; s=0
    while q%2==0: q//=2; s+=1
    z=2
    while pow(z,(P-1)//2,P)!=P-1: z+=1
    m=s; c=pow(z,q,P); t=pow(n,q,P); r=pow(n,(q+1)//2,P)
    while t!=1:
        i=0; tt=t
        while tt!=1: tt=tt*tt%P; i+=1
        b=pow(c,1<<(m-i-1),P); m=i; c=b*b%P; t=t*c%P; r=r*b%P
    return r
def interp(points,K):  # Lagrange->coeffs via Vandermonde solve, K points
    A=[[pow(x,j,P) for j in range(K)]+[y] for x,y in points[:K]]
    for c in range(K):
        piv=next((rr for rr in range(c,K) if A[rr][c]%P),None)
        if piv is None: return None
        A[c],A[piv]=A[piv],A[c]; iv=inv(A[c][c]); A[c]=[(v*iv)%P for v in A[c]]
        for rr in range(K):
            if rr!=c and A[rr][c]:
                f=A[rr][c]; A[rr]=[(A[rr][k]-f*A[c][k])%P for k in range(K+1)]
    return [A[rr][K] for rr in range(K)]
def evalp(co,x):
    r=0
    for c in reversed(co): r=(r*x+c)%P
    return r
data=[(r['x'],(r['unordered_pair'][0]%P, r['unordered_pair'][1]%P)) for r in rows if r.get('unordered_pair')]
print('nrows',len(rows),'present',len(data))
# fit sum poly s (degree7) robust
sumpts=[(x,(a+b)%P) for x,(a,b) in data]
random.seed(0); best=None
for _ in range(4000):
    sub=random.sample(sumpts,DEG+1); co=interp(sub,DEG+1)
    if co is None: continue
    cons=sum(1 for x,y in sumpts if evalp(co,x)==y)
    if best is None or cons>best[0]: best=(cons,co)
    if best[0]>=len(sumpts)-9: break
scons,s=best; print('sum consensus',scons,'/',len(sumpts))
# good records = sum matches
good=[(x,(a,b)) for x,(a,b) in data if evalp(s,x)==(a+b)%P]
bad=sorted(x for x,(a,b) in data if evalp(s,x)!=(a+b)%P)
print('nbad',len(bad),'ngood',len(good))
# fit product poly p (degree14)
prodpts=[(x,(a*b)%P) for x,(a,b) in good]
pp=interp(prodpts,2*DEG+1)
assert all(evalp(pp,x)==y for x,y in prodpts),'product fit fail'
# D = s^2 - 4p (degree 14); poly sqrt -> d (degree7)
def polymul(a,b):
    r=[0]*(len(a)+len(b)-1)
    for i,ai in enumerate(a):
        for j,bj in enumerate(b): r[i+j]=(r[i+j]+ai*bj)%P
    return r
s_full=s+[0]*(2*DEG+1-len(s))
D=[0]*(2*DEG+1)
s2=polymul(s,s)
for i in range(len(D)):
    D[i]=((s2[i] if i<len(s2) else 0)-4*(pp[i] if i<len(pp) else 0))%P
# sqrt: d degree 7, D degree 14, D[14-k]=sum
d=[0]*(DEG+1)
d[DEG]=tonelli(D[2*DEG]); assert d[DEG] is not None
for k in range(1,DEG+1):
    idx=2*DEG-k
    acc=0
    for j in range(1,k):
        if DEG-j>=0 and DEG-(k-j)>=0: acc=(acc+d[DEG-j]*d[DEG-(k-j)])%P
    d[DEG-k]=((D[idx]-acc)*inv(2*d[DEG]))%P
# verify d^2==D
assert polymul(d,d)[:len(D)]==D[:len(polymul(d,d))] or all((polymul(d,d)+[0]*9)[i]==D[i] for i in range(len(D))),'sqrt fail'
i2=inv(2)
f=[((s_full[i]+ (d[i] if i<len(d) else 0))*i2)%P for i in range(DEG+1)]
g=[((s_full[i]- (d[i] if i<len(d) else 0))*i2)%P for i in range(DEG+1)]
# verify f,g reproduce good pairs
for x,(a,b) in good:
    fv,gv=evalp(f,x),evalp(g,x)
    assert {fv,gv}=={a,b},(x,fv,gv,a,b)
lo,hi=(f,g) if f<=g else (g,f)
ans=','.join(map(str,lo))+'|'+','.join(map(str,hi))+'|'+','.join(map(str,bad))
open('ans31.txt','w').write(ans); print('ANSWER',ans)
