from drv import *
a,b=[x['observations.json'] for x in load(41)];S={};ok=True
for i,r,f in a['records']:
    g=f[-r:]+f[:-r] if r else f
    for k,v in enumerate(g):ok&=S.setdefault((i+k)%101,v)==v
print(ok,len(S));A1=','.join(str(S[i]) for i in a['indices'])
p=b['p'];L={};x=1
for e in range(p-1):L[x]=e;x=x*3%p
E=[L[y] for _,y in b['calibration']]
m=''.join(chr(pow(t,pow(E[j%8],-1,p-1),p)) for j,t in enumerate(b['target']))
go(41,[A1,m])
