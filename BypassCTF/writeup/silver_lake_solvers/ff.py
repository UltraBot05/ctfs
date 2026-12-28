def solve(A,b,p):
    n=len(A[0]);M=[r[:]+[v] for r,v in zip(A,b)]
    for c in range(n):
        r=next((r for r in range(c,len(M)) if M[r][c]%p),None)
        if r is None:return None
        M[c],M[r]=M[r],M[c];iv=pow(M[c][c],p-2,p);M[c]=[x*iv%p for x in M[c]]
        for k in range(len(M)):
            if k!=c and M[k][c]:f=M[k][c];M[k]=[(x-f*y)%p for x,y in zip(M[k],M[c])]
    return [M[i][n] for i in range(n)]
