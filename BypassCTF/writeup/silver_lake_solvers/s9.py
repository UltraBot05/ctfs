from drv import *
d=json.load(open('p9.json'))['data'];s={(0,0):(0,[])}
for i,r in enumerate(d['scores']):
    n={}
    for (m,q),(v,o) in s.items():
        for j,x in enumerate(r):
            if x is None or m>>j&1: continue
            k=(m|1<<j,q+(d['crew_group'][i]==d['job_type'][j]));y=(v-x,o+[j])
            if k not in n or y<n[k]: n[k]=y
    s=n
v,o=s[(1<<len(d['job_type']))-1,d['quota']]
step(10,[-v,o])
