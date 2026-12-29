import hashlib
exec(open('s8.py').read().split('m=len(sigs)')[0])
B=2**511
T=[];U=[]
for t,r,s in sigs:
    z=int.from_bytes(hashlib.sha512(t).digest(),'big'); si=pow(s,-1,n)
    T.append(r*si%n); U.append((z*si-B)%n)   # k_i - B = T_i d + U_i
# eliminate d with sig 0: d = (k0' - U0)/T0 ; k_i' = A_i k0' + C_i
iT0=pow(T[0],-1,n)
A=[T[i]*iT0%n for i in range(1,len(T))]; C=[(U[i]-T[i]*iT0*U[0])%n for i in range(1,len(T))]
m=len(A)
M=[[0]*(m+2) for _ in range(m+2)]
M[0][0]=1
for i in range(m): M[0][i+1]=A[i]; M[i+1][i+1]=n; M[m+1][i+1]=C[i]
M[m+1][m+1]=B
for row in lll(M,[20,25,30,35,40],target=B,ft="long double"):
    if abs(row[-1])==B:
        sg=1 if row[-1]>0 else -1
        k0p=sg*row[0]; d=(k0p-U[0])*iT0%n
        if ptmul(d,G,a,p)==pub:
            print(drawer('08-eighty-signed-lights',d.to_bytes(66,'big'))); raise SystemExit
print('not found')
