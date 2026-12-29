exec(open('r.py').read())
n,R,J=cur()
o={x['name']:x for x in R[0]['observations']}; k=o['card.json']['json']
planes=[]
for i in range(8):
    d=base64.b64decode(o['planes/%d.rle'%i]['base64']); b=[]
    for q in range(0,len(d),5): b+=[d[q]]*int.from_bytes(d[q+1:q+5],'little')
    planes.append(b)
m=[max((sum(((a>>i)&1)^p==((e>>j)&1) for a,e in k['samples']),i,p) for i in range(8) for p in (0,1))[1:] for j in range(8)]
assert len({i for i,_ in m})==8
def rec(order):
    return bytes(sum((((planes[order(j)][w]^m[j][1])&1)<<m[j][0]) for j in range(8)) for w in range(k['size']))
for f in (lambda j:j,lambda j:7-j):
    out=rec(f)
    if hashlib.sha256(out).hexdigest()==k['archive_sha256']: print('ok');a1=out[256:304].decode()
o=R[1]['observations'][0]['json'];p=o['modulus'];rows=[r for r in o['rows'] if r['unordered_pair']]
S=bw([(r['x'],sum(r['unordered_pair'])%p) for r in rows],8,9,p)
Q=bw([(r['x'],r['unordered_pair'][0]*r['unordered_pair'][1]%p) for r in rows],15,9,p)
def mul(a,b):
    c=[0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b): c[i+j]=(c[i+j]+x*y)%p
    return c
D=[(a-4*b)%p for a,b in zip(mul(S,S),Q)]
lead=next(t for t in range(p) if t*t%p==D[14]); d=[0]*8; d[7]=lead; inv=pow(2*lead,-1,p)
for i in range(6,-1,-1):
    have=sum(d[a]*d[7+i-a] for a in range(i+1,7))%p
    d[i]=(D[7+i]-have)*inv%p
assert mul(d,d)==D
h=pow(2,-1,p)
f=[(a+b)*h%p for a,b in zip(S,d)];g=[(a-b)*h%p for a,b in zip(S,d)]
f,g=sorted([f,g])
ev=lambda c,x:sum(v*pow(x,i,p) for i,v in enumerate(c))%p
bad=sorted(r['x'] for r in rows if sorted(r['unordered_pair'])!=sorted([ev(f,r['x']),ev(g,r['x'])]))
print(len(rows),len(bad))
fm=lambda l:','.join(map(str,l))
save(a1,f'{fm(f)}|{fm(g)}|{fm(bad)}')
