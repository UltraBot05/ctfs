import struct, json, random
raw=open('rec2.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
bl=recs[0]['observations'][0]['json']
W=bl['width']; traces=bl['traces']; capture=bl['capture']; maxf=bl['max_faults_per_output_bit']
N=len(traces)
print('W',W,'ntraces',N,'ncapture',len(capture),'maxfault',maxf)
NV=W+1  # 21 unknowns (20 mask + const)
rows=[inp | (1<<W) for inp,outp in traces]  # coeff vector incl constant term

def gf2_rref(eqs):
    # eqs: list of (coef(NV-bit), b). Return x (NV-bit) or None if not full rank / inconsistent.
    mat=[[c,b] for c,b in eqs]
    pivrow=[-1]*NV
    r=0
    for col in range(NV-1,-1,-1):
        sel=-1
        for k in range(r,len(mat)):
            if (mat[k][0]>>col)&1: sel=k;break
        if sel<0: continue
        mat[r],mat[sel]=mat[sel],mat[r]
        for k in range(len(mat)):
            if k!=r and (mat[k][0]>>col)&1:
                mat[k][0]^=mat[r][0]; mat[k][1]^=mat[r][1]
        pivrow[col]=r; r+=1
    if r<NV: return None
    x=0
    for col in range(NV):
        if mat[pivrow[col]][1]: x|=(1<<col)
    return x

def score(x,j):
    c=0
    for inp,outp in traces:
        if (bin((inp|(1<<W)) & x).count('1')&1)==((outp>>j)&1): c+=1
    return c

SOL=[None]*W
random.seed(0)
for j in range(W):
    best=(-1,None)
    for it in range(2000):
        pick=random.sample(range(N),NV)
        eqs=[(rows[k],(traces[k][1]>>j)&1) for k in pick]
        x=gf2_rref(eqs)
        if x is None: continue
        sc=score(x,j)
        if sc>best[0]: best=(sc,x)
        if sc>=N-maxf: break
    SOL[j]=best[1]
    assert best[0]>=N-maxf,(j,best[0])
print('all 20 output-bit affine functions solved')
A=[SOL[j]&((1<<W)-1) for j in range(W)]
C=[(SOL[j]>>W)&1 for j in range(W)]
def invert(o):
    eqs=[(A[j], ((o>>j)&1)^C[j]) for j in range(W)]
    # solve W-var system
    mat=[[c,b] for c,b in eqs]; pr=[-1]*W; r=0
    for col in range(W-1,-1,-1):
        sel=-1
        for k in range(r,len(mat)):
            if (mat[k][0]>>col)&1: sel=k;break
        if sel<0: continue
        mat[r],mat[sel]=mat[sel],mat[r]
        for k in range(len(mat)):
            if k!=r and (mat[k][0]>>col)&1: mat[k][0]^=mat[r][0];mat[k][1]^=mat[r][1]
        pr[col]=r;r+=1
    x=0
    for col in range(W):
        if pr[col]>=0 and mat[pr[col]][1]: x|=(1<<col)
    return x
ok=sum(1 for inp,outp in traces if invert(outp)==inp)
print('invert matches traces',ok,'/',N)
ins=[invert(o) for o in capture]
ans=','.join('%05x'%v for v in ins)
open('ans3.txt','w').write(ans)
print('ANSWER head',ans[:90])
print('count',len(ins))
