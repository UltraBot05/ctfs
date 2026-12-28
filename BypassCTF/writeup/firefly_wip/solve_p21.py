import struct, json, hashlib
raw=open('rec11.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
cm=recs[0]['observations'][0]['json']
P=cm['p']; probes=cm['probes']; target=cm['target']; TSHA=cm['answer_sha256']
N=17
def inv(a): return pow(a%P,P-2,P)
def solvemat(M,b):  # M NxN, b N -> x or None
    n=len(M); A=[M[i][:]+[b[i]] for i in range(n)]
    for c in range(n):
        piv=next((r for r in range(c,n) if A[r][c]%P),None)
        if piv is None: return None
        A[c],A[piv]=A[piv],A[c]; iv=inv(A[c][c]); A[c]=[(v*iv)%P for v in A[c]]
        for r in range(n):
            if r!=c and A[r][c]:
                f=A[r][c]; A[r]=[(A[r][k]-f*A[c][k])%P for k in range(n+1)]
    return [A[r][n] for r in range(n)]
# recover kernel k from a probe: out[i]=sum_j k[j]*in[(i-j)%N]; M[i][j]=in[(i-j)%N]
k=None
for inv_,outv in probes:
    M=[[inv_[(i-j)%N] for j in range(N)] for i in range(N)]
    k=solvemat(M,outv)
    if k: break
assert k
# verify kernel on all probes
def circ(k,x): return [sum(k[j]*x[(i-j)%N] for j in range(N))%P for i in range(N)]
assert all(circ(k,inx)==outx for inx,outx in probes), 'kernel verify failed'
# decrypt target: out=C_k@in, C_k[i][j]=k[(i-j)%N]; solve in
Ck=[[k[(i-j)%N] for j in range(N)] for i in range(N)]
msg=bytearray()
for blk in target:
    inx=solvemat(Ck,blk); assert inx
    msg+=bytes(inx)
s=bytes(msg).rstrip(b'\x00')
print('sha ok',hashlib.sha256(s).hexdigest()==TSHA)
assert hashlib.sha256(s).hexdigest()==TSHA
a=s.decode('ascii'); open('ans21.txt','w').write(a); print('ANSWER',a)
