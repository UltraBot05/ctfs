import struct, json, hashlib
raw=open('rec9.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
tf=recs[1]['observations'][0]['json']
W=tf['width']; probes=tf['probes']; target=tf['target']; TSHA=tf['answer_sha256']
def bit(x,j): return (x>>j)&1
def solve_gf2(rows):  # rows: (mask,rhs). returns dict var->val or None if inconsistent
    piv={}
    for mask,rhs in rows:
        m,r=mask,rhs
        while m:
            b=(m&-m).bit_length()-1
            if b in piv: pm,pr=piv[b]; m^=pm; r^=pr
            else: piv[b]=(m,r); break
        else:
            if r: return None  # 0=1
    # back-sub (free vars=0)
    sol={}
    for b in sorted(piv,reverse=True):
        m,r=piv[b]; v=r; mm=m&~(1<<b)
        while mm:
            bb=(mm&-mm).bit_length()-1; v^=sol.get(bb,0); mm^=(1<<bb)
        sol[b]=v
    return sol
# params[i] = (const, {j:a_j}, (u,v) or None)
params=[]
for i in range(W):
    cand=[None] if i<2 else [(u,v) for u in range(i) for v in range(u+1,i)]
    done=None
    for q in cand:
        rows=[]
        for inx,outx in probes:
            y=bit(outx,i)^bit(inx,i)
            if q is not None: y^= bit(inx,q[0])&bit(inx,q[1])
            # unknowns: var0=const, var(j+1)=a_j  j<i
            mask=1  # const
            for j in range(i):
                if bit(inx,j): mask|=(1<<(j+1))
            rows.append((mask,y))
        sol=solve_gf2(rows)
        if sol is not None:
            const=sol.get(0,0); a={j:sol.get(j+1,0) for j in range(i)}
            done=(const,a,q); break
    assert done is not None,('no fit bit',i)
    params.append(done)
def apply(inx):
    out=0
    for i in range(W):
        const,a,q=params[i]
        v=bit(inx,i)^const
        for j in range(i): v^= a[j]&bit(inx,j)
        if q is not None: v^= bit(inx,q[0])&bit(inx,q[1])
        out|=(v<<i)
    return out
# verify on probes
assert all(apply(inx)==outx for inx,outx in probes), 'param verify failed'
def invert(outx):
    inx=0
    for i in range(W):
        const,a,q=params[i]
        v=bit(outx,i)^const
        for j in range(i): v^= a[j]&bit(inx,j)
        if q is not None: v^= bit(inx,q[0])&bit(inx,q[1])
        inx|=(v<<i)
    return inx
msg=bytearray()
for outx in target:
    inx=invert(outx)
    msg += inx.to_bytes(3,'little')
# strip trailing zeros (packing trailing zero)
s=bytes(msg).rstrip(b'\x00')
print('sha match',hashlib.sha256(s).hexdigest()==TSHA, 'raw sha', hashlib.sha256(bytes(msg)).hexdigest()==TSHA)
for cand in (s, bytes(msg)):
    if hashlib.sha256(cand).hexdigest()==TSHA:
        a=cand.decode('ascii'); open('ans18.txt','w').write(a); print('ANSWER',a); break
else:
    print('no sha match; raw',bytes(msg))
