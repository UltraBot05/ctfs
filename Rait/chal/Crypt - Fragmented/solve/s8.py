import hashlib
from common import *
from ec import ptmul
D=R+'08-eighty-signed-lights/'
p=2**521-1
n=0x01fffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffa51868783bf2f966b7fcc0148f709a5d03bb5c9b8899c47aebb6fb71e91386409
a=p-3
G=(0x00c6858e06b70404e9cd9e3ecb662395b4429c648139053fb521f828af606b4d3dbaa14b5e77efe75928fe1dc127a2ffa8de3348b3c1856a429bf97e7e31c2e5bd66,
   0x011839296a789a3bc0045c8a5fb42c7d1bd998f54449579b446817afbd17273e662c97ee72995ef42640c550b9013fad0761353c7086a272c24088be94769fd16650)
pub=tuple(int(l,16) for l in open(D+'public-key.txt').read().split())
blocks=open(D+'signed-lines.txt','rb').read()[:-1].split(b'\n\n')
sigs=[]
for b in blocks:
    t,r,s=b.split(b'\n'); sigs.append((t,int(r,16),int(s,16)))
print(len(sigs))
m=len(sigs); B=2**511
T=[];U=[]
for t,r,s in sigs:
    z=int.from_bytes(hashlib.sha512(t).digest(),'big'); si=pow(s,-1,n)
    T.append(r*si%n); U.append((z*si-B)%n)
M=[[0]*(m+2) for _ in range(m+2)]
for i in range(m): M[i][i]=n*n
for i in range(m): M[m][i]=n*T[i]; M[m+1][i]=n*U[i]
M[m][m]=B; M[m+1][m+1]=B*n
for bkz in (30,):
    for row in lll(M,bkz):
        if abs(row[-1])==B*n:
            sg=1 if row[-1]>0 else -1
            for d in ((sg*row[m]//B)%n, (-sg*row[m]//B)%n):
                if ptmul(d,G,a,p)==pub:
                    print(drawer('08-eighty-signed-lights',d.to_bytes(66,'big'))); raise SystemExit
    print('retry with bkz')
