from drv import *
d=json.load(open('p6.json'))['data'];A,B=d['A'],d['B']
D_={(0,0):(0,1)}
for i in range(len(A)+1):
    for j in range(len(B)+1):
        if i==j==0: continue
        o=[]
        def add(a,b,w):
            if a>=0 and b>=0: v,c=D_[a,b];o.append((v+w,c))
        add(i-1,j,3);add(i,j-1,3);add(i-2,j,5);add(i,j-2,5)
        if i and j: add(i-1,j-1,0 if A[i-1]==B[j-1] else 4)
        if i>1 and j>1 and A[i-2]==B[j-1]!=A[i-1]==B[j-2]: add(i-2,j-2,2)
        m=min(o)[0];D_[i,j]=(m,sum(c for v,c in o if v==m))
v,c=D_[len(A),len(B)];step(7,[v,c%(10**9+7)])
