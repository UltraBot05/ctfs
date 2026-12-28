from drv import *
import itertools,collections,numpy as np
a,b=load(52);nono=a["damaged-clues.json"];a=b["observations.json"];p=a["p"];I={}
for L in 'ABCDEFG':
    P=[(x,y) for l,x,y in a['probes'] if l==L];c=collections.Counter()
    for (x,y),(u,v) in itertools.combinations(P,2):
        k=(y-v)*pow(x-u,-1,p)%p;c[k,(y-k*x)%p]+=1
    print(L,len(P),c.most_common(2));I[L]=[k for k,_ in c.most_common(3)]
r=[]
for cand in ([{l:I[l][0] for l in I}]):
    v=a['terminal']
    for l in reversed(a['program']):k,m=cand[l];v=(v-m)*pow(k,-1,p)%p
    print(v,hashlib.sha256(str(v).encode()).hexdigest()==a['answer_sha256']);A1=str(v)
a=nono;n=a["size"]
def pats(L):
    runs,tot=L['runs'],L['total'];k=runs.count(None);miss=tot-sum(r or 0 for r in runs);out=[]
    def place(rs,i,pos,v):
        if i==len(rs):out.append(v);return
        rest=sum(rs[i:])+len(rs)-i-1
        for p in range(pos,n-rest+1):place(rs,i+1,p+rs[i]+1,v|((1<<rs[i])-1)<<p)
    def fill(rs,left,kk):
        if None not in rs:
            if left==0:place(rs,0,0,0)
            return
        i=rs.index(None)
        for v in ([left] if kk==1 else range(1,left-kk+2)):fill(rs[:i]+[v]+rs[i+1:],left-v,kk-1)
    fill(runs,miss,k);return np.unique(np.array(out,np.int64))
C=[pats(l) for l in a['rows']+a['columns']];print(max(map(len,C)))
def cells(v,h):
    return [(v>>i&1) for i in range(n)]
sols=[];cnt=0
def prop(C):
    on=[0]*(2*n);un=[(1<<n)-1]*(2*n);C=list(C);dirty=set(range(2*n))
    # on[l]: bits known 1; un[l]: bits possibly 1
    while dirty:
        l=dirty.pop();c=C[l];c=c[((c&on[l])==on[l])&((c&~un[l])==0)]
        if not len(c):return None
        C[l]=c;o=int(np.bitwise_and.reduce(c));u=int(np.bitwise_or.reduce(c))
        for i in range(n):
            m=n+i if l<n else i;j=l%n
            if o>>i&1 and not on[m]>>j&1:on[m]|=1<<j;dirty.add(m)
            if not u>>i&1 and un[m]>>j&1:un[m]&=~(1<<j);dirty.add(m)
        on[l]|=o;un[l]&=u
    h=n//2;lo=[0]*6;hi=[0]*6
    for r in range(n):
        for c in range(n):
            x,y=on[r]>>c&1,un[r]>>c&1
            for k in [(r>=h)*2+(c>=h)]+([4] if r==c else [])+([5] if r+c==n-1 else []):lo[k]+=x;hi[k]+=y
    if any(not l<=t<=u for l,t,u in zip(lo,a['quadrants']+a['diagonals'],hi)):return None
    return C
def rec(C):
    global cnt;cnt+=1
    if len(sols)>1:return
    C=prop(C)
    if C is None:return
    k=[i for i in range(2*n) if len(C[i])>1]
    if not k:sols.append(''.join(str(int(C[r][0])>>i&1) for r in range(n) for i in range(n)));return
    i=min(k,key=lambda i:len(C[i]))
    # branch on most balanced bit
    j=max(range(n),key=lambda j:min((s:=int((C[i]>>j&1).sum())),len(C[i])-s))
    for v in (1,0):
        D=list(C);D[i]=C[i][(C[i]>>j&1)==v];rec(D)
rec(C);print('sols',len(sols),'nodes',cnt)
go(52,[sols[0],A1])
