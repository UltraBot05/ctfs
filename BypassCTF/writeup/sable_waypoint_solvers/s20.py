from drv import *
import collections,base64,zlib as Z
a,b=load(20);B=a['balances.json'];C=a['clearing.json'];M=a['merchant.json']
def dd(L):
    d={}
    for r in L:assert d.setdefault(r['id'],r)==r
    return list(d.values())
cr,ev,rf=dd(C['credits']),dd(M['events']),dd(M['refunds']);print(len(cr),len(ev),len(rf),M.keys(),C.keys())
off=collections.defaultdict(collections.Counter)
for r in C['clock_calibration']:off[r['terminal']][r['raw']-r['trusted']]+=1
off={k:v.most_common(1)[0][0] for k,v in off.items()}
rt=C['rates'];conv=lambda r,m:(2*rt[r][0]*m+rt[r][1])//(2*rt[r][1])
g=collections.defaultdict(lambda:([],[]))
for e in ev:g[e['terminal'],e['auth'],e['rate'],conv(e['rate'],e['minor'])][0].append((e['time'],e['id'],e))
for c in cr:g[c['terminal'],c['auth'],c['rate'],c['settled_minor']][1].append((c['raw_time']-off[c['terminal']],c['id'],c))
bal=dict(B['opening']);dest={};amb=0
for k,(p,q) in g.items():
    p.sort(key=lambda z:z[:2]);q.sort(key=lambda z:z[:2]);assert len(p)==len(q),k
    amb+=len({z[0] for z in p})<len(p)
    for (t,i,e),(u,_,c) in zip(p,q):
        assert u-t in(0,1),(k,t,u)
        bal[e['source']]-=e['minor'];bal[c['destination']]+=c['settled_minor'];dest[i]=(e,c['destination'])
for r in rf:
    e,d=dest[r['payment']];bal[e['source']]+=r['minor'];bal[d]-=conv(e['rate'],r['minor'])
R=[f"{k}:{v-bal[k]}" for k,v in sorted(B['reported_close'].items()) if v!=bal[k]];print(amb,R)
c=b['card.json'];S={}
for n,o in b.items():
    if n.startswith('shards/'):
        r=base64.b64decode(o['base64']);assert Z.crc32(r[:-4])==int.from_bytes(r[-4:],'big');S[int.from_bytes(r[:2],'big'),r[2]]=r[3:-4]
out=b''
for s in range(c['stripes']):
    for l in range(6):
        if (s,l) not in S:
            x=0
            for m in range(7):
                if m!=l:x^=int.from_bytes(S[s,m],'big')
            S[s,l]=x.to_bytes(c['block_bytes'],'big')
        out+=S[s,l]
out=out[:c['size']];print(hashlib.sha256(out).hexdigest()==c['archive_sha256'])
go(20,[','.join(R),out[256:304].decode()])
