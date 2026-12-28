from drv import *
import numpy as np,collections
a,b=load(14);a=a['damaged-clues.json'];b=b['network.json'];n=a['size']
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
E=collections.defaultdict(list);ix={x:i for i,x in enumerate(b['nodes'])};dag=True
for e in b['edges']:E[ix[e[1]]].append(e);dag&=ix[e[1]]<ix[e[2]]
print('dag',dag);N=len(ix);cp=[ix[x] for x in b['checkpoints']];cols={e[7] for e in b['edges']};full=sum(1<<c for c in cols)
lab=[collections.defaultdict(list) for _ in range(N)];lab[0][(None,0,0,0)]=[(0,0,0,0,(0,),'')]
def add(S,l):
    for m in S:
        if m[0]<=l[0] and m[1]<=l[1] and m[2]<=l[2] and m[3]<=l[3] and (m[0]<l[0] or m[4:]<=l[4:]):return
    S[:]=[m for m in S if not(l[0]<=m[0] and l[1]<=m[1] and l[2]<=m[2] and l[3]<=m[3] and (l[0]<m[0] or l[4:]<=m[4:]))]+[l]
fin=[]
for u in range(N):
    for (c0,ms,st,vo),S in lab[u].items():
        if u in cp:
            if st!=cp.index(u):continue
            st+=1
        for co,t,en,ri,path,vid in S:
            if u==N-1:
                if ms==full and st==2 and vo:fin.append((co,t,path,vid))
                continue
            for i,_,w,toll,dur,ee,rr,c,per,ph,sp in E[u]:
                d=t
                while (d-ph)%per>=sp:d+=1
                T=d+dur
                if T>b['deadline'] or en+ee>b['energy'] or ri+rr>b['risk']:continue
                v=ix[w];q=co+toll+(b['change_fee'] if c0 is not None and c!=c0 else 0)
                if v>cp[0] and st<1 or v>cp[1] and (st<2):continue
                add(lab[v][(c,ms|1<<c,st,vo)],(q,T,en+ee,ri+rr,path+(v,),vid))
                if st>=1 and not vo and c==b['permit_color']:
                    add(lab[v][(c,ms|1<<c,st,1)],(q-min(toll,b['permit_discount']),T,en+ee,ri+rr,path+(v,),i))
co,t,p,v=min(fin);A2='>'.join(b['nodes'][x] for x in p)+f'|{v}|{co}|{t}';print(A2)
go(14,[sols[0],A2])
