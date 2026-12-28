from drv import *
d=json.load(open('p32.json'))['data'];V=d['values'];n=len(V)
z=[(j-i,i,j) for i in range(n) for j in range(i+1,n+1) if (sum(V[i:j])-d['remainder'])%d['m']==0]
step(33,[len(z),*min(z)])
