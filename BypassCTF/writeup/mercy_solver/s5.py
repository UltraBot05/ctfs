import json,hashlib,hmac,numpy as np
exec(open('s4.py').read().replace('print(','(lambda *a:None)('))
P=json.loads(o2);ed=[]
for b in range(24): ed+=sorted(E[b])[:3 if b<8 else 2]
assert len(ed)==56
J=lambda v:json.dumps(v,separators=(',',':')).encode()
w=[int.from_bytes(hashlib.sha256(J(e)).digest()[:24],'big') for e in ed];target=int(P['checksum_decimal'])
def lll(B,delta=0.99):
    n=len(B);k=1
    mu=np.zeros((n,n));r=np.zeros(n)
    def gso(k):
        v=np.array(B[k],float)
        g=np.array(B[:k+1],float)@v
        rr=np.zeros(k+1)
        for j in range(k):
            rr[j]=g[j]-mu[j,:j]@rr[:j];mu[k,j]=rr[j]/r[j]
        r[k]=g[k]-mu[k,:k]@rr[:k]
    gso(0);it=0
    while k<n:
        it+=1;assert it<3_000_000
        gso(k)
        changed=False
        for j in range(k-1,-1,-1):
            q=int(round(mu[k,j]))
            if abs(mu[k,j])>0.51:
                B[k]=[a-q*b for a,b in zip(B[k],B[j])];mu[k,:j]-=q*mu[j,:j];mu[k,j]-=q;changed=True
        if changed: gso(k)
        if r[k]+mu[k,k-1]**2*r[k-1] < delta*r[k-1]:
            B[k],B[k-1]=B[k-1],B[k];gso(k-1);k=max(k-1,1)
        else:k+=1
    return B
n=56
# feed the weight column in 16-bit steps so double-precision GSO stays accurate
T=[[2*(i==j) for j in range(n)]+[0] for i in range(n)]+[[1]*(n+1)]
def big(row): # coefficient combination of the weight column
    last=row[n]; return sum(((row[i]-last)//2)*w[i] for i in range(n))+last*target
top=max(w).bit_length()
for sh in list(range(top-16,0,-16))+[0]:
    B=[row[:n+1]+[(big(row)>>sh)*4] for row in T]
    B=lll(B);T=[row[:n+1] for row in B]
    found=None
    for row in T:
        if all(abs(v)==1 for v in row) and big(row)==0:
            found=[(row[i]-row[n])//2*(-row[n]) for i in range(n)]
    print('shift',sh,flush=True)
    if found: break
bits=found
assert sum(b*x for b,x in zip(bits,w))==target and set(bits)<={0,1}
mat=[e[:3]+([e[4],e[3]] if b else [e[3],e[4]])+e[5:] for e,b in zip(ed,bits)]
F_=P['final_envelope'];pt=dec(mat,bytes.fromhex(F_['ciphertext_hex']))
print(''.join(map(str,bits)));print(hashlib.sha256(pt).hexdigest()==F_['plaintext_sha256'],hashlib.sha256(pt).hexdigest(),pt)
