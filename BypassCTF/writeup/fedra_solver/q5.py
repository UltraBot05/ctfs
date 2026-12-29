import json,collections,zlib
L=json.load(open('p3/1_left-register.json'))['records'];R=json.load(open('p3/1_right-register.json'))['records']
T=[]
for i in range(5):
    best=max((c[0][1],k,s,c[0][0]) for k in range(5) for s in (1,-1) for c in [collections.Counter(r['signature'][i]-s*l['signature'][k] for l in L for r in R).most_common(1)])
    T.append(best[1:]);print(i,best)
m=[]
for l in L:
    p=[s*l['signature'][k]+o for k,s,o in T]
    c=[r['id'] for r in R if sum(a==b for a,b in zip(p,r['signature']))>=4]
    assert len(c)==1,c;m.append((l['id'],c[0]))
assert len({b for a,b in m})==len(m)
json.dump(','.join(f'{a}:{b}' for a,b in sorted(m)),open('a5.json','w'))
j=json.load(open('p3/2_inscriptions.json'));A=j['alphabet'];n=j['original_length']
out={}
for r in j['records']:
    c=next((x for x in r['copies'] if len(x)==n+1),None)
    if c: base={c[:i]+c[i+1:] for i in range(n+1)}
    else:
        c=r['copies'][0];base={c[:i]+a+c[i:] for i in range(n) for a in A}
    sols=set()
    for b in base:
        for i in range(n):
            for a in A:
                t=b[:i]+a+b[i+1:]
                if zlib.crc32(t.encode())==r['crc32']: sols.add(t)
    def ed(a,b):
        row=list(range(len(b)+1))
        for i,x in enumerate(a,1):
            prev,row[0]=row[0],i
            for k,y in enumerate(b,1): prev,row[k]=row[k],min(row[k]+1,row[k-1]+1,prev+(x!=y))
        return row[-1]
    sols=[s for s in sols if all(ed(s,x)<=2 for x in r['copies'])]
    assert len(sols)==1,(r['index'],sols);out[r['index']]=sols[0]
print(sorted(out))
json.dump(''.join(out[k] for k in sorted(out)),open('a6.json','w'))
