from drv import *
import collections,itertools
a,b=load(10);a=a['parallel-corpus.json'];b=b['observations.json']
N=collections.defaultdict(collections.Counter);V=collections.defaultdict(collections.Counter);TT={'um':'present','es':'future','ak':'past'};bad=0
def parse(u):
    w=u.split();s=[x for x in w if x[:2]=='qu' and x.endswith(('il','or'))];o=[x for x in w if x[:2]=='za' and x.endswith(('il','or'))]
    assert len(s)==len(o)==1,u
    v=[x for x in w if x not in(s[0],o[0])];assert len(v)==1 and v[0][-2:] in TT,u
    return s[0][2:],v[0],o[0][2:]
q=0
for e in a['examples']:
    s,v,o=parse(e['utterance']);g=e['gloss'];q+='?' in g
    N[s][g[0],g[1]]+=1;N[o][g[3],g[4]]+=1;V[v[:-2]][g[2]]+=1;bad+=TT[v[-2:]]!=g[5]
print('missing',q,'tense bad',bad)
for d in (N,V):
    for k,c in d.items():
        r=[x for x in c if '?' not in x and x!='?'];
        if len(r)!=1:print('AMBIG',k,c)
print({k:max((n,x) for x,n in c.items() if '?' not in x)[1] for k,c in N.items()})
f=lambda c:max((n,x) for x,n in c.items() if '?' not in x)[1]
G=[]
for u in a['queries']:
    s,v,o=parse(u);x=f(N[s]);y=f(N[o]);G.append('-'.join([*x,f(V[v[:-2]]),*y,TT[v[-2:]]]))
A1='|'.join(G).lower();print(A1[:200])
P=b['probes'];m=len(P);W=24
X=[sum((x>>i&1)<<j for j,(x,_) in enumerate(P)) for i in range(W)]
Y=[sum(((y^x)>>i&1)<<j for j,(x,y) in enumerate(P)) for i in range(W)]
one=(1<<m)-1;F=[]
for i in range(W):
    B={}
    def red(v,t):
        while v:
            h=v.bit_length()
            if h not in B:return v,t
            v^=B[h][0];t^=B[h][1]
        return 0,t
    for v,t in [(one,1<<30)]+[(X[j],1<<j) for j in range(i)]:
        v,t=red(v,t)
        if v:B[v.bit_length()]=(v,t)
    y,t=red(Y[i],0);S=[]
    if i<2:S=[(t,None)] if not y else []
    else:
        def full(v,t):
            for h in sorted(B,reverse=True):
                if v>>(h-1)&1:v^=B[h][0];t^=B[h][1]
            return v,t
        y,t=full(Y[i],0)
        for p in itertools.combinations(range(i),2):
            z,u=full(X[p[0]]&X[p[1]],0)
            if z==y:S.append((t^u,p))
    F.append(S)
    if len(S)!=1:print(i,'sols',len(S))
def inv(y):
    x=0
    for i in range(W):
        t,p=F[i][0];v=(y>>i&1)^(t>>30&1)^((t&x&(1<<30)-1).bit_count()&1)
        if p:v^=x>>p[0]&x>>p[1]&1
        x|=v<<i
    return x
m=b''.join(inv(y).to_bytes(3,'little') for y in b['target']);print(m)
go(10,[A1,m.rstrip(b'\0').decode()])
