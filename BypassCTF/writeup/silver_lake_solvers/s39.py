from drv import *
d=json.load(open('p39.json'))['data'];E,S=d['edges'],d['schedule']
for o in (S,sorted(range(len(E)),key=lambda j:S[j])):
    p=list(range(d['nodes']));r=[None]*len(d['queries'])
    for t,j in enumerate(o,1):
        a,b=E[j];a,b=p[a],p[b];p=[b if x==a else x for x in p]
        for i,(x,y) in enumerate(d['queries']):
            if r[i] is None and p[x]==p[y]:r[i]=t
    if step(40,r):break
