exec(open('r.py').read())
n,R,J=cur()
o,a=J
m=[]
for j in range(8):
    sc,i,k=max((sum(((l>>i)&1)^k==((p>>j)&1) for l,p in o['probes']),i,k) for i in range(8) for k in (0,1)); m.append((i,k)); 
assert len({i for i,_ in m})==8
nib=[]
for p in o['channel']:
    w=0
    for j,(i,k) in enumerate(m): w|=(((p>>j)&1)^k)<<i
    syn=0
    for pos in range(1,8):
        if w>>(pos-1)&1: syn^=pos
    if syn: w^=1<<(syn-1)
    nib.append(sum(((w>>(pos-1))&1)<<(3-t) for t,pos in enumerate((3,5,6,7))))
msg=bytes(nib[i]<<4|nib[i+1] for i in range(0,len(nib),2))
print(hashlib.sha256(msg).hexdigest()==o['answer_sha256']); a1=msg.decode()
A,B,S,D,I=(a[k] for k in ('first','second','substitution','deletion','insertion'))
N,M=len(A),len(B)
V=[[0]*(M+1) for _ in range(N+1)]; C=[['']*(M+1) for _ in range(N+1)]
for i in range(N,-1,-1):
    for j in range(M,-1,-1):
        if i==N and j==M: continue
        opts=[]
        if i<N and j<M: opts.append((S[A[i]][B[j]]+V[i+1][j+1],'M'+C[i+1][j+1]))
        if i<N: opts.append((D[A[i]]+V[i+1][j],'D'+C[i+1][j]))
        if j<M: opts.append((I[B[j]]+V[i][j+1],'I'+C[i][j+1]))
        V[i][j],C[i][j]=min(opts)
save(a1,f'{V[0][0]}|{C[0][0]}')
