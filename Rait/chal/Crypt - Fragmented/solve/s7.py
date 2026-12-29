import re,random
from ec import *
from common import R,drawer
D=R+'07-a-curve-of-our-own/'
nums=lambda f:[int(x) for x in re.findall(r'\d+',open(D+f).read())]
p,a,b=nums('curve.txt'); G=tuple(nums('base-point.txt')); A=tuple(nums('first-station.txt')); B=tuple(nums('second-station.txt'))
p2=p*p
a2=a+p*random.randrange(1,p); b2=b+p*random.randrange(1,p)
def lift(P):
    x,y=P
    f=(y*y-(x**3+a2*x+b2))%p2
    y2=(y-f*pow(2*y,-1,p))%p2   # Hensel
    return (x,y2)
def phi(P):
    P=lift(P); Q=ptmul(p-1,P,a2,p2)
    dx=(P[0]-Q[0])%p2; dy=(P[1]-Q[1])%p2
    assert dx%p==0
    return (dx//p)*pow(dy,-1,p)%p
k=phi(A)*pow(phi(G),-1,p)%p
assert ptmul(k,G,a,p)==A
S=ptmul(k,B,a,p)
print(drawer('07-a-curve-of-our-own',S[0].to_bytes(32,'big')))
