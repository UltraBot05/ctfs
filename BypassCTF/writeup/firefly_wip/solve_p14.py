import struct, json
raw=open('rec7.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
al=recs[1]['observations'][0]['json']
A=al['first']; B=al['second']; SUB=al['substitution']; DEL=al['deletion']; INS=al['insertion']
na,nb=len(A),len(B)
INF=float('inf')
# dp[i][j] = min cost to align A[i:],B[j:]
dp=[[INF]*(nb+1) for _ in range(na+1)]
dp[na][nb]=0
for i in range(na,-1,-1):
    for j in range(nb,-1,-1):
        if i==na and j==nb: continue
        best=INF
        if i<na and j<nb: best=min(best, SUB[A[i]][B[j]]+dp[i+1][j+1])  # M
        if i<na: best=min(best, DEL[A[i]]+dp[i+1][j])  # D
        if j<nb: best=min(best, INS[B[j]]+dp[i][j+1])  # I
        dp[i][j]=best
cost=dp[0][0]
# reconstruct lexicographically smallest op string (D<I<M)
i=j=0; ops=''
while i<na or j<nb:
    # try D, then I, then M
    if i<na and DEL[A[i]]+dp[i+1][j]==dp[i][j]:
        ops+='D'; i+=1
    elif j<nb and INS[B[j]]+dp[i][j+1]==dp[i][j]:
        ops+='I'; j+=1
    else:
        ops+='M'; i+=1; j+=1
print('cost',cost,'ops len',len(ops))
ans='%d|%s'%(cost,ops)
print('ANSWER:',ans[:80],'...')
open('ans14.txt','w').write(ans)
