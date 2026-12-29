import pickle,hashlib,zlib,struct,itertools,collections,json
L=pickle.load(open('inner.pkl','rb'))
def parts(mg):
    P=collections.defaultdict(list); bad=0; tot={}
    for sp,dp,k,d in L:
        if d[:4]!=mg: continue
        seq,p,t,n=struct.unpack('>HHHH',d[4:12])
        if len(d)!=16+n or zlib.crc32(d[:-4])!=int.from_bytes(d[-4:],'big'): bad+=1; continue
        tot[seq]=t
        b=d[12:12+n]
        if b not in P[(seq,p)]: P[(seq,p)].append(b)
    return P,tot,bad
anchor=[json.loads(d[4:]) for *_,d in L if d[:4]==b'LDC3'][0]['anchor_sha256']
P,tot,bad=parts(b'LDP3'); print('ldp bad',bad,tot,{k:len(v) for k,v in P.items()})
disp=None
for combo in itertools.product(*[P[(0,i)] for i in range(tot[0])]):
    c=b''.join(combo)
    if hashlib.sha256(c).hexdigest()==anchor: disp=zlib.decompress(c).decode(); print('match',disp,len(c))
A,tot,bad=parts(b'LDA3'); print('lda bad',bad,len(tot))
recs={}
for s in sorted(tot):
    v=[A[(s,i)] for i in range(tot[s])]
    print(s,tot[s],sum(len(x)>1 for x in v),sum(len(x[0]) for x in v),end='; ')
    recs[s]=v
pickle.dump((disp,recs),open('recs.pkl','wb'))
