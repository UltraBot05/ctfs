from drv import *
import collections
a,b=load(36);a=a['observations.json']
I={(s,o):(i,n) for s,i,o,n in a['probes']};s=0;m=''
for o in a['target']:i,s=I[s,o];m+=str(i)
R=b['right-register.json'];L=b['left-register.json']['records'];T=[]
for j in range(5):
    T.append(max((collections.Counter(r[j]-g*l[i] for l,r in R['calibration']).most_common(1)[0][::-1]+(i,g) for i in range(5) for g in(1,-1)),))
print(T);o=[]
for l in L:
    v=[g*l['signature'][i]+d for n,d,i,g in T];c=[r['id'] for r in R['records'] if sum(x==y for x,y in zip(v,r['signature']))>=4];assert len(c)==1;o.append(l['id']+':'+c[0])
go(36,[m,','.join(sorted(o))])
