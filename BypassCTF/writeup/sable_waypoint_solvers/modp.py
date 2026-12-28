def solve(A,p):
    A=[r[:] for r in A];n=len(A[0])-1;r=0;piv=[]
    for c in range(n):
        q=next((i for i in range(r,len(A)) if A[i][c]%p),None)
        if q is None:return None
        A[r],A[q]=A[q],A[r];v=pow(A[r][c],-1,p);A[r]=[x*v%p for x in A[r]]
        for i in range(len(A)):
            if i!=r and A[i][c]:f=A[i][c];A[i]=[(x-f*y)%p for x,y in zip(A[i],A[r])]
        r+=1
    return [A[i][-1] for i in range(n)]
