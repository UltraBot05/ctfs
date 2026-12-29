from common import *
D=R+'09-the-quantum-proof-cabinet/'
rp=lambda f:[int(x) for x in open(D+f).read().split()]
q=3329; N=64
a1,a2,b1,b2=rp('a1.txt'),rp('a2.txt'),rp('b1.txt'),rp('b2.txt')
def mat(a):  # M[i][j]: coeff i of a*x^j
    M=[[0]*N for _ in range(N)]
    for j in range(N):
        for i in range(N):
            k=i-j; M[i][j]=a[k]%q if k>=0 else (-a[k+N])%q
    return M
def inv_mod(M):
    n=len(M); A=[row[:]+[int(i==j) for j in range(n)] for i,row in enumerate(M)]
    for c in range(n):
        r=next(r for r in range(c,n) if A[r][c]%q); A[c],A[r]=A[r],A[c]
        iv=pow(A[c][c],-1,q); A[c]=[x*iv%q for x in A[c]]
        for r in range(n):
            if r!=c and A[r][c]:
                f=A[r][c]; A[r]=[(x-f*y)%q for x,y in zip(A[r],A[c])]
    return [row[n:] for row in A]
mm=lambda X,Y:[[sum(X[i][k]*Y[k][j] for k in range(len(Y)))%q for j in range(len(Y[0]))] for i in range(len(X))]
mv=lambda X,v:[sum(X[i][k]*v[k] for k in range(len(v)))%q for i in range(len(X))]
A1i=inv_mod(mat(a1)); Mt=mm(mat(a2),A1i)         # e2 = b' + Mt e1
bp=[(x-y)%q for x,y in zip(b2,mv(Mt,b1))]
# lattice rows: (e1 part, e2 part, embed)
L=[]
for i in range(N): L.append([int(i==j) for j in range(N)]+[Mt[k][i] for k in range(N)]+[0])
for i in range(N): L.append([0]*N+[q*int(i==j) for j in range(N)]+[0])
L.append([0]*N+bp+[1])
for bkz in (None,20):
    for row in lll(L,bkz):
        if abs(row[-1])==1 and max(abs(x) for x in row)<=2:
            sg=row[-1]; e1=[sg*x for x in row[:N]]
            s=mv(A1i,[(x-y)%q for x,y in zip(b1,e1)]); s=[x if x<q//2 else x-q for x in s]
            assert all(-2<=x<=2 for x in s)
            print(drawer('09-the-quantum-proof-cabinet',bytes(x+2 for x in s))); raise SystemExit
    print('lll not enough')
