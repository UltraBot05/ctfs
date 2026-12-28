from drv import *
import zlib as Z
a,b=load(18);a=a['alignment.json'];b=b['inscriptions.json']
F,S=a['first'],a['second'];f,s=len(F),len(S);D=[[0]*(s+1) for _ in range(f+1)]
def op(i,j):
    r=[]
    if i<f:r.append((D[i+1][j]+a['deletion'][F[i]],'D'))
    if j<s:r.append((D[i][j+1]+a['insertion'][S[j]],'I'))
    if i<f and j<s:r.append((D[i+1][j+1]+a['substitution'][F[i]][S[j]],'M'))
    return min(r)
for i in range(f,-1,-1):
    for j in range(s,-1,-1):
        if (i,j)!=(f,s):D[i][j]=op(i,j)[0]
i=j=0;o=''
while (i,j)!=(f,s):
    k=op(i,j)[1];o+=k;i+=k!='I';j+=k!='D'
A1=f'{D[0][0]}|{o}'
def ed(x,y):
    p=list(range(len(y)+1))
    for i,c in enumerate(x,1):
        q=[i]
        for j,d in enumerate(y,1):q.append(min(p[j]+1,q[-1]+1,p[j-1]+(c!=d)))
        p=q
    return p[-1]
al=b['alphabet'];n=b['original_length'];out=[]
for r in sorted(b['records'],key=lambda r:r['index']):
    C=set()
    for c in sorted(r['copies'],key=len,reverse=True):
        base={c[:i]+c[i+1:] for i in range(len(c))} if len(c)>n else {c[:i]+z+c[i:] for i in range(len(c)+1) for z in al}
        for q in base:
            for i in range(n):
                for z in al:
                    w=q[:i]+z+q[i+1:]
                    if Z.crc32(w.encode())==r['crc32'] and all(ed(w,x)<=2 for x in r['copies']):C.add(w)
        if C:break
    print(r['index'],C);out+=[*C][:1]
go(18,[A1,''.join(out)])
