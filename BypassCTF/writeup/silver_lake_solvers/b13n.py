from a0 import *
d=json.load(open('w13.json',encoding='utf-8'))['cases'];q=d[1]['observations'][0]['json'];N=q['size']
def place(runs,n=N):
    out=[]
    def rec(k,pos,m):
        if k==len(runs):out.append(m);return
        rest=sum(runs[k+1:])+len(runs)-k-1
        for s in range(pos,n-runs[k]-rest+1):rec(k+1,s+runs[k]+1,m|((1<<runs[k])-1)<<s)
    rec(0,0,0);return out
def cands(l):
    r=l['runs'];miss=[i for i,x in enumerate(r) if x is None];rem=l['total']-sum(x for x in r if x)
    if not miss:return place(r)
    out=set()
    for a in range(1,rem):
        rr=list(r);rr[miss[0]]=a;rr[miss[1]]=rem-a;out.update(place(rr))
    return list(out)
R=[cands(l) for l in q['rows']];C=[cands(l) for l in q['columns']]
print(sum(map(len,R)),sum(map(len,C)))
bit=lambda m,i:m>>i&1
def propagate(R,C):
    ch=True
    while ch:
        ch=False
        for i in range(N):
            if not R[i]:return False
            a=~0;o=0
            for m in R[i]:a&=m;o|=m
            for j in range(N):
                if bit(a,j) or not bit(o,j):
                    v=bit(a,j);k=len(C[j]);C[j]=[m for m in C[j] if bit(m,i)==v]
                    if len(C[j])!=k:ch=True
        R,C=C,R  # transpose roles: swap and do again
        for i in range(N):
            if not R[i]:return False
            a=~0;o=0
            for m in R[i]:a&=m;o|=m
            for j in range(N):
                if bit(a,j) or not bit(o,j):
                    v=bit(a,j);k=len(C[j]);C[j]=[m for m in C[j] if bit(m,i)==v]
                    if len(C[j])!=k:ch=True
        R,C=C,R
    return True
def extra(rows):
    g=[[bit(rows[i],j) for j in range(N)] for i in range(N)];h=N//2
    qd=[sum(g[i][j] for i in r for j in c) for r in (range(h),range(h,N)) for c in (range(h),range(h,N))]
    return qd==q['quadrants'] and [sum(g[i][i] for i in range(N)),sum(g[i][N-1-i] for i in range(N))]==q['diagonals']
sols=[]
def search(R,C):
    R=[list(x) for x in R];C=[list(x) for x in C]
    if not propagate(R,C):return
    if all(len(x)==1 for x in R):
        if extra([x[0] for x in R]):sols.append([x[0] for x in R])
        return
    i=min((i for i in range(N) if len(R[i])>1),key=lambda i:len(R[i]))
    for m in R[i]:
        R2=list(R);R2[i]=[m];search(R2,C)
        if len(sols)>1:return
search(R,C);print('solutions',len(sols))
a2=''.join(str(bit(r,j)) for r in sols[0] for j in range(N))
for a1 in json.load(open('a13_1.json')):
    if go(14,[a1,a2]):break
