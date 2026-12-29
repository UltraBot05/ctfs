exec(open('r.py').read())
import random; random.seed(0)
n,R,J=cur()
k=J[0]; W=k['width']; T=k['traces']
def solve2(eqs):  # (vec,rhs) over GF2, W+1 unknowns
    piv={}
    for v,r in eqs:
        for b,(pv,pr) in piv.items():
            if v>>b&1: v^=pv;r^=pr
        if not v: 
            if r: return None
            continue
        b=v.bit_length()-1
        for c,(pv,pr) in list(piv.items()):
            if pv>>b&1: piv[c]=(pv^v,pr^r)
        piv[b]=(v,r)
    if len(piv)<W+1: return None
    return sum(piv[b][1]<<b for b in range(W+1))
rows=[]
for j in range(W):
    E=[(x|1<<W,y>>j&1) for x,y in T]
    while True:
        s=solve2(random.sample(E,W+3))
        if s is not None and sum(bin(v&s).count('1')&1!=r for v,r in E)<=k['max_faults_per_output_bit']: break
    rows.append(s)
out=[]
for y in k['capture']:
    x=solve2([(rows[j]&((1<<W)-1) | 0, (y>>j&1)^(rows[j]>>W&1)) for j in range(W)]+[(1<<W,0)])
    out.append(x&((1<<W)-1))
a1=','.join('%05x'%x for x in out)
o=R[1]['observations']; c=o[0]['json']; p=c['field']; G=collections.defaultdict(list)
for x in o[1:]:
    d=base64.b64decode(x['base64']); sid=x['name'].split('/')[-1].split('.')[0]
    G[d[:10]].append((d[10],struct.unpack('>20H',d[11:]),sid))
chunks={};bad=set()
for t,S in G.items():
    coefs=[]
    for col in range(20):
        P=bw([(s[0],s[1][col]) for s in S],8,2,p); assert P is not None; coefs.append(P)
        for xx,v,sid in S:
            if sum(cc*pow(xx,i,p) for i,cc in enumerate(P[col] if False else P))%p!=v[col]: bad.add(sid)
    fr=bytes(coefs[col][r] for r in range(8) for col in range(20))
    idx,ln=fr[0],fr[1]; txt=fr[2:2+ln]
    assert zlib.crc32(fr[:2+ln])==int.from_bytes(fr[2+ln:6+ln],'big'); chunks[idx]=txt
assert sorted(chunks)==list(range(len(chunks))); print(len(G),len(bad))
a2=b''.join(chunks[i] for i in sorted(chunks)).decode()+'|'+','.join(sorted(bad))
save(a1,a2)
