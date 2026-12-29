from common import *
from sympy import Poly, symbols, ZZ
from Crypto.Cipher import PKCS1_v1_5
from Crypto.PublicKey import RSA
D=R+'03-coffee-on-the-key-card/'
N=int(open(D+'n.txt').read()); e=int(open(D+'e.txt').read())
card=open(D+'card.txt').read().strip()
i=card.index('?'); j=card.rindex('?')+1
H,Lo=int(card[:i]),int(card[j:]); u=j-i; l=len(card)-j
print(len(card),i,u,l)
c0=(H*10**(u+l)+Lo)*pow(10**l,-1,N)%N   # f(x)=x+c0, root x0 = middle digits
X=10**u; m,t=5,5
x=symbols('x')
f=Poly(x+c0,x,domain=ZZ)
polys=[Poly(N**(m-k),x,domain=ZZ)*f**k for k in range(m)]+[Poly(x**k,x,domain=ZZ)*f**m for k in range(t)]
dim=len(polys)
M=[[int(P.coeff_monomial(x**k))*X**k for k in range(dim)] for P in polys]
B=lll(M)
for row in B[:3]:
    g=Poly(sum((row[k]//X**k)*x**k for k in range(dim)),x)
    for r in g.ground_roots():
        if 0<=r<X:
            p=int(H*10**(u+l)+int(r)*10**l+Lo)
            if N%p==0:
                q=N//p; d=pow(e,-1,(p-1)*(q-1))
                k=RSA.construct((N,e,d,p,q))
                print(PKCS1_v1_5.new(k).decrypt(bytes.fromhex(open(D+'message.hex').read().strip()),None)); raise SystemExit
