exec(open('r.py').read())
from fractions import Fraction as Fr
n,R,J=cur()
o,q=J
for sign in (1,-1):
    C=[None]*101; ok=True
    for st,rot,fr in o['records']:
        for i in range(16):
            v=fr[(i-sign*rot)%16]; p=(st+i)%101
            if C[p] not in (None,v): ok=False
            C[p]=v
    if ok:
        a1=','.join(str(C[i]) for i in o['indices'])
        if hashlib.sha256(a1.encode()).hexdigest()==o['answer_sha256']: print('ok',sign);break
G=collections.defaultdict(list)
for ch,t,l in q['tie_points']: G[ch].append((t,l))
par={}
for ch,P in G.items():
    best=None
    for (x1,y1),(x2,y2),(x3,y3) in itertools.combinations(P,3):
        if len({x1,x2,x3})<3: continue
        d1=Fr(y2-y1,x2-x1); d2=Fr(y3-y2,x3-x2); a=(d2-d1)/(x3-x1)
        if a.denominator!=1 or a<=0: continue
        b=d1-a*(x1+x2)
        if b.denominator!=1: continue
        a,b=int(a),int(b); c=y1-a*x1*x1-b*x1
        cnt=sum(a*x*x+b*x+c==y for x,y in P)
        if best is None or cnt>best[0]: best=(cnt,a,b,c)
        if cnt>len(P)//2: break
    par[ch]=best[1:]; print(ch,best[0],len(P))
res=[]
for ch,l in q['targets']:
    a,b,c=par[ch]
    s=[t for t in range(100000) if a*t*t+b*t+c==l]; assert len(s)==1,(ch,l,s); res.append(s[0])
a2=','.join(map(str,res)); print(hashlib.sha256(a2.encode()).hexdigest()==q['answer_sha256'])
save(a1,a2)
