from drv import *
P=10**9+7;d=json.load(open('p13.json'))['data'];x=d['initial'];o=[]
for q in d['operations']:
    l,r=q[1:3]
    if q[0]=='query': o.append([sum(x[l:r])%P,sum(v*v for v in x[l:r])%P])
    else: x[l:r]=[(q[3]*v+q[4])%P for v in x[l:r]]
step(14,o)
