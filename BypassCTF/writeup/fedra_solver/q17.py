import json,itertools,random,hashlib,collections
j=json.load(open('p9/1_inventory.json'))
cl=collections.defaultdict(list)
for i in j['items']: cl[i['class']].append(i)
C=[[(sum(x['mass'] for x in s),sum(x['flux'] for x in s),[x['id'] for x in s]) for s in itertools.combinations(cl[k],n)] for k,n in enumerate(j['class_counts'])]
print([len(c) for c in C])
def comb(ls):
    r=[(0,0,[])]
    for l in ls: r=[(a+x,b+y,s+t) for a,b,s in r for x,y,t in l]
    return r
left=comb([C[0],C[2],C[3]]) if True else 0
d={(a,b):s for a,b,s in left}
sols=[]
for x in C[1]:
    for y in C[4]:
        k=(j['total_mass']-x[0]-y[0],j['total_flux']-x[1]-y[1])
        if k in d: sols.append(sorted(d[k]+x[2]+y[2]))
assert len(sols)==1
json.dump(','.join(sols[0]),open('a17.json','w'));print(sols[0])
o=json.load(open('p9/2_observations.json'));E=o['constraints'];N=sorted({x for a,b,_ in E for x in (a,b)})
random.seed(1)
for it in range(20000):
    p={N[0]:0};es=E[:];random.shuffle(es)
    ch=True
    while ch:
        ch=False
        for a,b,d in es:
            if a in p and b not in p: p[b]=p[a]+d;ch=True;break
            if b in p and a not in p: p[a]=p[b]-d;ch=True;break
    if sum(p[b]-p[a]!=d for a,b,d in E)==6: break
for r in (False,True):
    a=','.join(sorted(N,key=p.get,reverse=r))
    if hashlib.sha256(a.encode()).hexdigest()==o['answer_sha256']: print(a,r);json.dump(a,open('a18.json','w'))
