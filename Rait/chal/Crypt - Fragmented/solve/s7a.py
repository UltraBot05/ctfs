import re
from ec import *
from common import R
D=R+'07-a-curve-of-our-own/'
nums=lambda f:[int(x) for x in re.findall(r'\d+',open(D+f).read())]
p,a,b=nums('curve.txt'); G=tuple(nums('base-point.txt'))
for name,k in [('p',p),('p+1',p+1)]: print(name, ptmul(k,G,a,p))
print((4*a**3+27*b**2)%p)
