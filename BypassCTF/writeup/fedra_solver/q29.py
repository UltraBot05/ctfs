import json,zlib,struct,collections,itertools,glob,os
import numpy as np
j=json.load(open('p15/1_compound-lexicon.json'));sy=j['symbols'];E=j['examples']
A=np.array([[e['gloss'].count(s) for s in sy] for e in E]);b=np.array([len(e['encoded']) for e in E])
assert np.linalg.matrix_rank(A)==32
ln=np.linalg.lstsq(A,b,rcond=None)[0].round().astype(int);assert (A@ln==b).all()
D={}
for e in E:
    o=0
    for s in e['gloss']:
        w=e['encoded'][o:o+ln[sy.index(s)]];o+=len(w);assert D.setdefault(s,w)==w
assert not any(a!=c and c.startswith(a) for a in D.values() for c in D.values()) and len(set(D.values()))==32
t=json.load(open('p15/1_long-inscription.json'));s=t['encoded'];inv={v:k for k,v in D.items()};msg='';o=0
while o<len(s):
    for n in (2,3,4):
        if s[o:o+n] in inv: msg+=inv[s[o:o+n]];o+=n;break
    else: raise Exception('decode')
print(len(msg)==t['symbol_count'],zlib.crc32(msg.encode())==t['crc32'])
a=msg+'|'+','.join(D[x] for x in sy);json.dump(a,open('a29.json','w'))
c=json.load(open('p15/2_rack-card.json'));p=c['field'];G=collections.defaultdict(dict)
for f in glob.glob('p15/2_*.bin'):
    d=open(f,'rb').read();G[d[:10]][d[10]]=(os.path.basename(f)[2:-4],struct.unpack('>20H',d[11:]))
def interp(xs,cols):
    n=len(xs);M=[[pow(x,k,p) for k in range(n)]+[cols[i][q] for q in range(20)] for i,x in enumerate(xs)]
    for col in range(n):
        r=next(r for r in range(col,n) if M[r][col]);M[col],M[r]=M[r],M[col];iv=pow(M[col][col],-1,p);M[col]=[v*iv%p for v in M[col]]
        for r in range(n):
            if r!=col and M[r][col]: f=M[r][col];M[r]=[(u-f*v)%p for u,v in zip(M[r],M[col])]
    return [M[k][n:] for k in range(n)]
chunks={};bad=[]
for tag,sh in G.items():
    xs=sorted(sh);sols=[]
    for ex in itertools.combinations(xs,c['corrupt_per_group']):
        keep=[x for x in xs if x not in ex]
        co=interp(keep[:8],[sh[x][1] for x in keep[:8]])
        if all(sum(co[k][q]*pow(x,k,p) for k in range(8))%p==sh[x][1][q] for x in keep[8:] for q in range(20)) and all(v<256 for r in co for v in r): sols.append((ex,co))
    assert len(sols)==1,(tag,len(xs),len(sols))
    ex,co=sols[0];bad+=[sh[x][0] for x in ex]
    fr=bytes(v for r in co for v in r);idx,L=fr[0],fr[1]
    assert zlib.crc32(fr[:2+L])==struct.unpack('>I',fr[2+L:6+L])[0] and not any(fr[6+L:])
    chunks[idx]=fr[2:2+L].decode()
assert sorted(chunks)==list(range(len(chunks)))
a=''.join(chunks[i] for i in sorted(chunks))+'|'+','.join(sorted(bad));print(a);json.dump(a,open('a30.json','w'))
