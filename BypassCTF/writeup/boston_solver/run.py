import sqlite3,hashlib,struct,zlib,collections,binascii,json
EV='file:evidence.sqlite?mode=ro'
DISP=b'DISPATCH-7F28A63F4593D42F905D8196743FA30CE3D93266E8DAFF88'
def load_parts():
    c=sqlite3.connect(EV,uri=True);seqs=collections.defaultdict(dict);tot={}
    for sq,part,total,payload,crc in c.execute('select sequence,part,total,payload,crc from archive'):
        if (binascii.crc32(payload)&0xffffffff)!=(crc&0xffffffff):continue  # drop decoys
        seqs[sq][part]=payload;tot[sq]=total
    out={}
    for sq in seqs:
        assert sorted(seqs[sq])==list(range(tot[sq])),'seq %d parts %s total %d'%(sq,sorted(seqs[sq]),tot[sq])
        out[sq]=b''.join(seqs[sq][p] for p in range(tot[sq]))
    return out
def decrypt(seq,cipher,previous):
    ks=hashlib.shake_256(b'BI'+struct.pack('>I',seq)+previous).digest(len(cipher))
    return zlib.decompress(bytes(a^b for a,b in zip(cipher,ks)))
def parse_blocks(blob):
    assert blob[:4]==b'PLR4';off=4;blocks=[]
    while off<len(blob):
        if blob[off:off+4]==b'PLR4':off+=4;continue
        if off+8>len(blob):break
        hlen=struct.unpack('>I',blob[off:off+4])[0];off+=4
        fcnt=struct.unpack('>I',blob[off:off+4])[0];off+=4
        H=json.loads(blob[off:off+hlen]);off+=hlen
        files=[]
        for _ in range(fcnt):
            nl=struct.unpack('>H',blob[off:off+2])[0];off+=2
            sz=struct.unpack('>I',blob[off:off+4])[0];off+=4
            name=blob[off:off+nl].decode();off+=nl
            files.append((name,blob[off:off+sz]));off+=sz
        blocks.append((H,files))
    return blocks
def chk(ans,H):
    exp=H.get('answer_sha256')
    if exp and hashlib.sha256(ans.encode()).hexdigest()!=exp:raise SystemExit('ANSWER SHA MISMATCH '+H.get('record','?'))
    return ans

# ---- solvers: fn(H, files) -> answer str ; files = list[(name,bytes)] ----
def one(files):return files[0][1]

def solve_phase_mesh(H,files):
    d=json.loads(one(files));p=d['modulus'];nodes=d['nodes'];anchor,av=d['anchor']
    edge={}
    for r in d['readings']:edge[(r['a'],r['b'])]=r['delta']%p;edge[(r['b'],r['a'])]=(-r['delta'])%p
    phase={n:(av+edge[(anchor,n)])%p for n in nodes if n!=anchor};phase[anchor]=av%p
    for _ in range(8):
        np_={anchor:av%p}
        for v in nodes:
            if v==anchor:continue
            cnt=collections.Counter((phase[u]+edge[(u,v)])%p for u in nodes if u!=v)
            np_[v]=cnt.most_common(1)[0][0]
        if np_==phase:break
        phase=np_
    alt=sorted(r['id'] for r in d['readings'] if (phase[r['b']]-phase[r['a']])%p!=r['delta']%p)
    return ",".join(str(phase[n]) for n in nodes)+"|"+",".join(alt)

def solve_fragment_pool(H,files):
    d=json.loads(one(files));term=d['terminal'];frames=collections.defaultdict(dict)
    for hx in d['pages']:
        b=bytes.fromhex(hx)
        if (binascii.crc32(b[:-4])&0xffffffff)!=struct.unpack('<I',b[-4:])[0]:continue
        fid=struct.unpack('<I',b[0:4])[0];frames[fid][b[4]]=b[6:-4]
    byid={}
    for fid,parts in frames.items():
        body=b''.join(parts[i] for i in sorted(parts))
        if len(body)<38:continue
        if hashlib.blake2s(body[:22],digest_size=12).digest()!=body[22:34]:continue
        if (binascii.crc32(body[:34])&0xffffffff)!=struct.unpack('<I',body[34:38])[0]:continue
        byid[body[22:34].hex()]=(body[2:14].hex(),body[14:22])
    chain=[];cur=term;Z='00'*12;seen=set()
    while cur!=Z and cur in byid and cur not in seen:
        seen.add(cur);parent,payload=byid[cur];chain.append(payload);cur=parent
    chain.reverse();return b''.join(chain).decode('ascii')

def solve_causal_order(H,files):
    import z3;d=json.loads(one(files));ev=d['events'];idx={e:i for i,e in enumerate(ev)};n=len(ev)
    pos=[z3.Int('p%d'%i) for i in range(n)];s=z3.Solver();s.add(z3.Distinct(pos))
    for p in pos:s.add(p>=0,p<n)
    for a,b in d['precedence']:s.add(pos[idx[a]]<pos[idx[b]])
    for g in d['groups']:
        mem=g['members'];s.add(z3.Sum([pos[idx[m]] for m in mem])==g['slot_sum'])
        rk={m:r+1 for r,m in enumerate(sorted(mem))}
        s.add(z3.Sum([rk[m]*pos[idx[m]] for m in mem])==g['weighted'])
    cnt=0
    while s.check()==z3.sat and cnt<20000:
        mdl=s.model();order=[None]*n
        for i,e in enumerate(ev):order[mdl[pos[i]].as_long()]=e
        ans=",".join(order)
        if (binascii.crc32(ans.encode())&0xffffffff)==d['order_crc32']:return ans
        s.add(z3.Or([pos[i]!=mdl[pos[i]].as_long() for i in range(n)]));cnt+=1
    raise SystemExit('causal: no CRC match')

def solve_twofold(H,files):
    import z3;d=json.loads(one(files));items=d['items']
    x=[z3.Int('x%d'%i) for i in range(len(items))];s=z3.Solver()
    for xi in x:s.add(z3.Or(xi==0,xi==1))
    s.add(z3.Sum([x[i]*items[i]['mass'] for i in range(len(items))])==d['total_mass'])
    s.add(z3.Sum([x[i]*items[i]['flux'] for i in range(len(items))])==d['total_flux'])
    for cls,cnt in enumerate(d['class_counts']):
        s.add(z3.Sum([x[i] for i in range(len(items)) if items[i]['class']==cls])==cnt)
    assert s.check()==z3.sat
    mdl=s.model();return ",".join(sorted(items[i]['id'] for i in range(len(items)) if mdl[x[i]].as_long()==1))

def solve_scarred(H,files):
    d=json.loads(one(files));L=d['original_length'];alpha=d['alphabet']
    recs=sorted(d['records'],key=lambda r:r['index'])
    out=[]
    for r in recs:
        copies=r['copies'];crc=r['crc32'];cand=set()
        base=next((c for c in copies if len(c)==L+1),None)
        if base is not None:
            for i in range(len(base)):
                dd=base[:i]+base[i+1:];cand.add(dd)
                for j in range(len(dd)):
                    for ch in alpha:
                        if ch!=dd[j]:cand.add(dd[:j]+ch+dd[j+1:])
        else:
            base=next(c for c in copies if len(c)==L-1)
            for i in range(len(base)+1):
                for ch in alpha:
                    ins=base[:i]+ch+base[i:];cand.add(ins)
                    for j in range(len(ins)):
                        for c2 in alpha:
                            if c2!=ins[j]:cand.add(ins[:j]+c2+ins[j+1:])
        hit=next((s for s in cand if len(s)==L and (binascii.crc32(s.encode())&0xffffffff)==crc),None)
        if hit is None:raise SystemExit('scarred: no CRC for index %s'%r['index'])
        out.append(hit)
    return "".join(out)

def solve_lane_perm(H,files):
    fd={name:body for name,body in files}
    card=json.loads(fd['card.json']);size=card['size'];W=card['width']
    cals=[(bytes.fromhex(o),bytes.fromhex(e)) for o,e in card['calibration']]
    perm=[0]*W;mask=[0]*W
    for i in range(W):
        best=(-1,0,0)
        for p in range(W):
            cnt=collections.Counter(e[i]^o[p] for o,e in cals)
            m,c=cnt.most_common(1)[0]
            if c>best[0]:best=(c,p,m)
        perm[i]=best[1];mask[i]=best[2]
    inv=[0]*W
    for i,p in enumerate(perm):inv[p]=i
    lanes=[fd['lanes/%d.bin'%j] for j in range(W)]
    nwords=len(lanes[0])
    stream=bytearray()
    for w in range(nwords):
        for p in range(W):
            i=inv[p];stream.append(lanes[i][w]^mask[i])
    stream=bytes(stream[:size])
    assert hashlib.sha256(stream).hexdigest()==card['archive_sha256'],'lane sha'
    return stream[256:256+48].decode('ascii')


def _solve_lin(A,b):
    from fractions import Fraction as F
    n=len(A);M=[[F(x) for x in A[i]]+[F(b[i])] for i in range(n)]
    for col in range(n):
        piv=next((r for r in range(col,n) if M[r][col]!=0),None)
        if piv is None:return None
        M[col],M[piv]=M[piv],M[col];pv=M[col][col];M[col]=[x/pv for x in M[col]]
        for r in range(n):
            if r!=col and M[r][col]!=0:
                f=M[r][col];M[r]=[M[r][k]-f*M[col][k] for k in range(n+1)]
    return [M[i][n] for i in range(n)]

def solve_perspective(H,files):
    from fractions import Fraction as F
    import itertools
    d=json.loads(one(files));ctrl=[(x,y,F(u),F(v)) for x,y,u,v in d['control']]
    def model(sub):
        A=[];b=[]
        for x,y,u,v in sub:
            A.append([x,y,1,0,0,0,-u*x,-u*y]);b.append(101*u)
            A.append([0,0,0,x,y,1,-v*x,-v*y]);b.append(101*v)
        return _solve_lin(A,b)
    def inliers(m):
        a,bb,c,dd,e,f,g,h=m;cnt=0
        for x,y,u,v in ctrl:
            den=g*x+h*y+101
            if den!=0 and a*x+bb*y+c==u*den and dd*x+e*y+f==v*den:cnt+=1
        return cnt
    best=None;bn=0
    for sub in itertools.combinations(ctrl,4):
        m=model(sub)
        if m is None:continue
        n=inliers(m)
        if n>bn:bn=n;best=m
        if bn>=len(ctrl)-5 and bn>=20:break
    a,bb,c,dd,e,f,g,h=best;U,V=F(d['photograph'][0]),F(d['photograph'][1])
    # (a-Ug)x+(b-Uh)y = -(c-101U); (d-Vg)x+(e-Vh)y = -(f-101V)
    A2=[[a-U*g,bb-U*h],[dd-V*g,e-V*h]];b2=[-(c-101*U),-(f-101*V)]
    xy=_solve_lin(A2,b2);x=xy[0];y=xy[1]
    assert x.denominator==1 and y.denominator==1,'non-integer source'
    return "%d,%d"%(x,y)


def solve_unglossed(H,files):
    fd={n:json.loads(b) for n,b in files}
    lex=fd['compound-lexicon.json'];examples=lex['examples'];symbols=lex['symbols']
    lo,hi=lex['minimum_lexeme_length'],lex['maximum_lexeme_length']
    # build supports per example (enforce intra-example repeats)
    exs=[]
    for ex in examples:
        g=ex['gloss'];E=ex['encoded'];L=len(E);sup=[]
        for l1 in range(lo,hi+1):
            for l2 in range(lo,hi+1):
                l3=L-l1-l2
                if not(lo<=l3<=hi):continue
                cw=(E[:l1],E[l1:l1+l2],E[l1+l2:])
                ok=all(cw[i]==cw[j] for i in range(3) for j in range(3) if g[i]==g[j])
                if ok:sup.append(cw)
        exs.append((g,sup))
    syms=set(s for ex in examples for s in ex['gloss'])
    dom={s:set() for s in syms}
    for g,sup in exs:
        for cw in sup:
            for i,s in enumerate(g):dom[s].add(cw[i])
    changed=True
    while changed:
        changed=False
        for g,sup in exs:
            kept=[cw for cw in sup if all(cw[i] in dom[g[i]] for i in range(3))]
            for i,s in enumerate(g):
                allowed={cw[i] for cw in kept}
                if dom[s]-allowed:
                    dom[s]&=allowed;changed=True
    code={}
    for s in syms:
        assert len(dom[s])==1,'unglossed not singleton %s:%d'%(s,len(dom[s]))
        code[s]=next(iter(dom[s]))
    # prefix-free check
    vals=list(code.values());assert len(set(vals))==len(vals),'dup codewords'
    for a in vals:
        for b in vals:
            if a!=b and b.startswith(a):raise SystemExit('not prefix-free')
    cw2sym={v:k for k,v in code.items()}
    li=fd['long-inscription.json'];E=li['encoded'];pos=0;out=[]
    while pos<len(E):
        for l in range(lo,hi+1):
            if E[pos:pos+l] in cw2sym:out.append(cw2sym[E[pos:pos+l]]);pos+=l;break
        else:raise SystemExit('parse stuck at %d'%pos)
    decoded=''.join(out)
    assert len(decoded)==li['symbol_count'],'count %d'%len(decoded)
    assert (binascii.crc32(decoded.encode())&0xffffffff)==li['crc32'],'crc'
    return decoded+'|'+','.join(code[s] for s in symbols)

import z3
def _solve_red(d):
    jobs=d['jobs'];crews=d['crews'];fees=d['fees'];IT=d['initial_travel']
    TT=d['transfer_time'];TF=d['transfer_fee'];tc=d['travel_charge']
    nJ=len(jobs);nC=len(crews)
    ear=[j['earliest'] for j in jobs];lf=[j['latest_finish'] for j in jobs]
    dur=[j['duration'] for j in jobs];eq=[j['equipment'] for j in jobs]
    rdy=[c['ready'] for c in crews]
    cands=[]  # (c,f,s,cost,intervals,lexval)
    for c in range(nC):
        for f in range(nJ):
            if fees[c][f] is None:continue
            sf=max(ear[f],rdy[c]+IT[c][f]);ff=sf+dur[f]
            if ff>lf[f]:continue
            for s in range(nJ):
                if s==f or fees[c][s] is None:continue
                ss=max(ear[s],ff+TT[f][s]);fs=ss+dur[s]
                if fs>lf[s]:continue
                cost=fees[c][f]+fees[c][s]+TF[f][s]+IT[c][f]*tc
                iv=[]
                if eq[f]:iv.append((sf,ff))
                if eq[s]:iv.append((ss,fs))
                lexval=f*(nJ**(2*(nC-c)-1))+s*(nJ**(2*(nC-c)-2))
                cands.append((c,f,s,cost,iv,lexval))
    V=[z3.Bool('y%d'%i) for i in range(len(cands))]
    opt=z3.Optimize()
    for c in range(nC):
        opt.add(z3.PbEq([(V[i],1) for i in range(len(cands)) if cands[i][0]==c],1))
    for t in range(nJ):
        opt.add(z3.PbEq([(V[i],1) for i in range(len(cands)) if cands[i][1]==t or cands[i][2]==t],1))
    def ov(a,b):return a[0]<b[1] and b[0]<a[1]
    for i in range(len(cands)):
        for j in range(i+1,len(cands)):
            if cands[i][0]==cands[j][0]:continue
            if any(ov(x,y) for x in cands[i][4] for y in cands[j][4]):
                opt.add(z3.Or(z3.Not(V[i]),z3.Not(V[j])))
    cost=z3.Sum([z3.If(V[i],cands[i][3],0) for i in range(len(cands))])
    h=opt.minimize(cost)
    assert opt.check()==z3.sat
    optcost=opt.lower(h)
    optcost=optcost.as_long() if hasattr(optcost,'as_long') else int(str(optcost))
    # phase2 lex tie-break
    opt2=z3.Optimize()
    for c in opt.assertions():opt2.add(c)
    opt2.add(cost==optcost)
    opt2.minimize(z3.Sum([z3.If(V[i],cands[i][5],0) for i in range(len(cands))]))
    assert opt2.check()==z3.sat;m=opt2.model()
    chosen={}
    for i in range(len(cands)):
        if z3.is_true(m[V[i]]):chosen[cands[i][0]]=(cands[i][1],cands[i][2])
    parts=[]
    for c in range(nC):
        f,s=chosen[c];parts.append('%s:%s>%s'%(crews[c]['id'],jobs[f]['id'],jobs[s]['id']))
    return '|'.join(parts)+'|'+str(optcost)


def par(x):return bin(x).count('1')&1
def _solve_trellis(fd):
    ke=fd['known-experiments.json'];M=ke['memory'];NC=ke['output_channels']
    samples=[]  # (x, (o0,o1,o2))
    for ex in ke['training']:
        inp=ex['input'];out=ex['output'];h=0
        for i,ch in enumerate(inp):
            b=int(ch);x=((h<<1)|b)&31
            ob=tuple(int(out[i*NC+k]) for k in range(NC))
            samples.append((x,ob));h=x&15
    masks=[];pols=[]
    for k in range(NC):
        best=(-1,1,0)
        for mask in range(1,32):
            for pol in (0,1):
                c=sum(1 for x,ob in samples if (par(x&mask)^pol)==ob[k])
                if c>best[0]:best=(c,mask,pol)
        masks.append(best[1]);pols.append(best[2])
    cap=fd['capture.json'];enc=cap['encoded'];N=cap['payload_bytes']*8+cap['tail_bits']
    obs=[tuple(int(enc[i*NC+k]) for k in range(NC)) for i in range(N)]
    def emit(st,b):
        x=((st<<1)|b)&31;return x&15,tuple(par(x&masks[k])^pols[k] for k in range(NC))
    INF=float('inf');dp=[INF]*16;dp[0]=0;back=[]
    for i in range(N):
        nd=[INF]*16;bk=[(-1,-1)]*16
        for st in range(16):
            if dp[st]==INF:continue
            for b in (0,1):
                nxt,o=emit(st,b);cost=dp[st]+sum(o[k]!=obs[i][k] for k in range(NC))
                if cost<nd[nxt]:nd[nxt]=cost;bk[nxt]=(st,b)
        dp=nd;back.append(bk)
    # end state 0
    st=0;bits=[]
    for i in range(N-1,-1,-1):
        pst,b=back[i][st];bits.append(b);st=pst
    bits.reverse()
    payload=bits[:cap['payload_bytes']*8]
    by=bytes(int(''.join(map(str,payload[i:i+8])),2) for i in range(0,len(payload),8))
    msg=by[:-4];crc=int.from_bytes(by[-4:],'big')
    assert (binascii.crc32(msg)&0xffffffff)==crc,'trellis crc fail'
    return msg.decode('ascii')+'|'+','.join(map(str,masks))+'|'+''.join(map(str,pols))


def solve_red_dispatch(H,files):
    d=json.loads(one(files))
    return _solve_red(d)


def solve_trellis_echo(H,files):
    fd={n:json.loads(b) for n,b in files}
    return _solve_trellis(fd)


def solve_seating(H,files):
    import z3;d=json.loads(one(files));names=d['names'];idx={n:i for i,n in enumerate(names)};n=len(names)
    pos=[z3.Int('p%d'%i) for i in range(n)];s=z3.Solver();s.add(z3.Distinct(pos))
    for p in pos:s.add(p>=0,p<n)
    for cn in d['constraints']:
        a=pos[idx[cn['a']]];b=pos[idx[cn['b']]];v=cn['value'];k=cn['kind']
        diff=z3.If(a-b>=0,a-b,b-a)
        if k=='before':s.add(a<b)
        elif k=='distance':s.add(diff==v)
        elif k=='parity':s.add(diff%2==v)
        elif k=='gap':s.add(diff>=v)
        else:raise SystemExit('seat kind '+k)
    assert s.check()==z3.sat;m=s.model();order=[None]*n
    for i,nm in enumerate(names):order[m[pos[i]].as_long()]=nm
    return ",".join(order)


def solve_dendrite(H,files):
    d=json.loads(one(files));leaves=d['leaves']
    reps=collections.defaultdict(list)
    for a,b,v in d['replicates']:reps[frozenset((a,b))].append(v)
    td={k:collections.Counter(v).most_common(1)[0][0] for k,v in reps.items()}
    def dist(A,B):
        a=next(iter(A));b=next(iter(B));return td[frozenset((a,b))]
    clusters=[frozenset([l]) for l in leaves];merges=[]
    while len(clusters)>1:
        best=None
        for i in range(len(clusters)):
            for j in range(i+1,len(clusters)):
                h=dist(clusters[i],clusters[j])
                if best is None or h<best[0]:best=(h,i,j)
        h,i,j=best;u=clusters[i]|clusters[j]
        merges.append((h,u))
        clusters=[c for k,c in enumerate(clusters) if k not in (i,j)]+[u]
    merges.sort(key=lambda x:x[0])
    return ";".join("%d:%s"%(h,",".join(sorted(u))) for h,u in merges)


def solve_affine(H,files):
    fd=dict(files);card=json.loads(fd['card.json']);cal=card['calibration'];E=fd['capture.bin']
    best=(-1,1,0)
    for p in range(len(cal)):
        for q in range(p+1,len(cal)):
            i1,o1=cal[p];i2,o2=cal[q];dd=(i1-i2)%256
            if dd%2==0:continue
            a=((o1-o2)*pow(dd,-1,256))%256
            if a%2==0:continue
            b=(o1-a*i1)%256
            cnt=sum(1 for ii,oo in cal if (a*ii+b)%256==oo%256)
            if cnt>best[0]:best=(cnt,a,b)
    _,a,b=best;ainv=pow(a,-1,256);fb=card['initial_feedback'];out=bytearray()
    for i,e in enumerate(E):
        inp=(ainv*((e-b)%256))%256;out.append(inp^fb);fb=e
    out=bytes(out[:card['size']])
    assert hashlib.sha256(out).hexdigest()==card['archive_sha256'],'affine sha'
    return out[256:256+48].decode('ascii')


def _gauss_mod(A,b,p):
    n=len(A);M=[[x%p for x in A[i]]+[b[i]%p] for i in range(n)]
    for c in range(n):
        piv=next((r for r in range(c,n) if M[r][c]%p),None)
        if piv is None:return None
        M[c],M[piv]=M[piv],M[c];iv=pow(M[c][c],-1,p);M[c]=[(x*iv)%p for x in M[c]]
        for r in range(n):
            if r!=c and M[r][c]:
                f=M[r][c];M[r]=[(M[r][k]-f*M[c][k])%p for k in range(n+1)]
    return [M[i][n] for i in range(n)]

def _matinv_mod(M,p):
    n=len(M);A=[[M[i][j]%p for j in range(n)]+[1 if i==j else 0 for j in range(n)] for i in range(n)]
    for c in range(n):
        piv=next((r for r in range(c,n) if A[r][c]%p),None);A[c],A[piv]=A[piv],A[c]
        iv=pow(A[c][c],-1,p);A[c]=[(x*iv)%p for x in A[c]]
        for r in range(n):
            if r!=c and A[r][c]:
                f=A[r][c];A[r]=[(A[r][k]-f*A[c][k])%p for k in range(2*n)]
    return [row[n:] for row in A]

def solve_composite(H,files):
    import random
    d=json.loads(one(files));p=d['p'];probes=d['probes'];n=len(probes)
    Mrows=[];cvec=[]
    for j in range(6):
        rows=[(pr[0],pr[1][j]) for pr in probes]
        rnd=random.Random(12345+j);best=(-1,None)
        idxs=list(range(n))
        for _ in range(400):
            sub=rnd.sample(idxs,7)
            A=[rows[i][0]+[1] for i in sub];y=[rows[i][1] for i in sub]
            sol=_gauss_mod(A,y,p)
            if sol is None:continue
            inl=sum(1 for inv,outv in rows if (sum(sol[k]*inv[k] for k in range(6))+sol[6])%p==outv%p)
            if inl>best[0]:best=(inl,sol)
            if inl>=n-5:break
        sol=best[1];Mrows.append(sol[:6]);cvec.append(sol[6])
    Minv=_matinv_mod(Mrows,p)
    msg=bytearray()
    for t in d['target']:
        diff=[(t[k]-cvec[k])%p for k in range(6)]
        x=[sum(Minv[i][k]*diff[k] for k in range(6))%p for i in range(6)]
        msg.extend(x)
    while msg and msg[-1]==0:msg.pop()
    return bytes(msg).decode('ascii')


def _ham_encode(nib):
    n3=(nib>>3)&1;n2=(nib>>2)&1;n1=(nib>>1)&1;n0=nib&1
    p1=n3^n2^n0;p2=n3^n1^n0;p4=n2^n1^n0
    return [p1,p2,n3,p4,n2,n1,n0]  # canonical idx0..6 = positions1..7
def _ham_decode(c):
    s1=c[0]^c[2]^c[4]^c[6];s2=c[1]^c[2]^c[5]^c[6];s4=c[3]^c[4]^c[5]^c[6]
    e=s1+2*s2+4*s4
    c=list(c)
    if e:c[e-1]^=1
    return (c[2]<<3)|(c[4]<<2)|(c[5]<<1)|c[6]
def solve_sheared(H,files):
    fd={n:json.loads(b) for n,b in files}
    cal=fd['codebook-calibration.json'];training=cal['training']
    tag2plane={pt['tag']:pt['actual_plane'] for pt in cal['plane_tags']}
    canon=[_ham_encode(nib) for nib,obs in training]
    sigma=[0]*7;pol=[0]*7
    for k in range(7):
        best=(-1,0,0)
        for c in range(7):
            for b in (0,1):
                cnt=sum(1 for i,(nib,obs) in enumerate(training) if obs[k]==(canon[i][c]^b))
                if cnt>best[0]:best=(cnt,c,b)
        sigma[k]=best[1];pol[k]=best[2]
    assert sorted(sigma)==list(range(7)),'sigma not perm %s'%sigma
    cap=fd['capture.json'];W=cap['word_count'];bits=cap['bits'];planes=cap['planes']
    # chunk i -> exported index tag2plane[planes[i]]
    Oexp=[None]*7
    for i,tag in enumerate(planes):
        k=tag2plane[tag];Oexp[k]=bits[i*W:(i+1)*W]
    nibs=[]
    for w in range(W):
        canonw=[0]*7
        for k in range(7):canonw[sigma[k]]=int(Oexp[k][w])^pol[k]
        nibs.append(_ham_decode(canonw))
    by=bytes((nibs[i]<<4)|nibs[i+1] for i in range(0,len(nibs),2))
    msg=by[:-4];crc=int.from_bytes(by[-4:],'big')
    assert (binascii.crc32(msg)&0xffffffff)==crc,'sheared crc'
    return msg.decode('ascii')+'|'+','.join(map(str,sigma))+'|'+''.join(map(str,pol))


def _gf2_solve(rows,nv):
    # rows: list of (mask, rhs); returns solution int (bit i = var i) or None
    rows=[(m,r) for m,r in rows]
    piv={}
    for m,r in rows:
        for b in range(nv):
            if (m>>b)&1:
                if b in piv:
                    pm,pr=piv[b];m^=pm;r^=pr
                else:
                    if m: piv[b]=(m,r)
                    break
    sol=0
    # back-substitute: build from pivots (assume full rank over nv)
    # re-solve via echelon
    order=sorted(piv)
    # construct solution
    x=[0]*nv
    for b in sorted(piv,reverse=True):
        m,r=piv[b];val=r
        for bb in range(nv):
            if bb!=b and (m>>bb)&1:val^=x[bb]
        x[b]=val
    s=0
    for i in range(nv):s|=(x[i]<<i)
    return s
def _gf2_matinv(M,n):
    # M: list of n row-masks (n bits). returns inverse rows list.
    aug=[M[i]|(1<<(n+i)) for i in range(n)]
    r=0
    for c in range(n):
        piv=next((i for i in range(r,n) if (aug[i]>>c)&1),None)
        aug[r],aug[piv]=aug[piv],aug[r]
        for i in range(n):
            if i!=r and (aug[i]>>c)&1:aug[i]^=aug[r]
        r+=1
    return [aug[i]>>n for i in range(n)]
def solve_binary_lattice(H,files):
    import random
    d=json.loads(one(files));W=d['width'];traces=d['traces'];cap=d['capture']
    Mrows=[0]*W;cvec=0
    for j in range(W):
        rnd=random.Random(99+j);best=(-1,None)
        for _ in range(600):
            sub=rnd.sample(traces,W+1)
            rows=[((inp|(1<<W)),(out>>j)&1) for inp,out in sub]
            sol=_gf2_solve(rows,W+1)
            if sol is None:continue
            mask=sol&((1<<W)-1);const=(sol>>W)&1
            inl=sum(1 for inp,out in traces if (bin(inp&mask).count('1')^const)&1==((out>>j)&1))
            if inl>best[0]:best=(inl,(mask,const))
            if inl>=len(traces)-d['max_faults_per_output_bit']:break
        mask,const=best[1];Mrows[j]=mask
        if const:cvec|=(1<<j)
    Minv=_gf2_matinv(Mrows,W)
    outs=[]
    for o in cap:
        vec=o^cvec
        inp=0
        for i in range(W):
            if bin(Minv[i]&vec).count('1')&1:inp|=(1<<i)
        outs.append('%05x'%inp)
    return ','.join(outs)


def _ae_cand(b):
    out=[]
    for rev in ('A','B'):
        try:
            if rev=='A':
                pt=b[0];ord_=b[1];plen=int.from_bytes(b[2:4],'little');crc=int.from_bytes(b[4:8],'little')
            else:
                crc=int.from_bytes(b[0:4],'big');ord_=b[4];pt=b[5];plen=int.from_bytes(b[6:8],'big')
            payload=b[8:8+plen]
            if len(payload)!=plen or plen==0 or plen%2:continue
            key=(pt^(ord_*29))&255;uw=bytes(x^key for x in payload)
            exp=bytearray()
            for i in range(0,len(uw),2):
                if rev=='A':cnt,val=uw[i],uw[i+1]
                else:val,cnt=uw[i],uw[i+1]
                if cnt==0:raise ValueError
                exp.extend([val]*cnt)
            prev=0;plain=bytearray()
            for dd in exp:p=dd^prev;plain.append(p);prev=p
            if (binascii.crc32(plain)&0xffffffff)==crc:
                out.append((ord_,pt,crc,bytes(plain)))
        except Exception:pass
    return out
def solve_archive_echoes(H,files):
    fd=dict(files);card=json.loads(fd['directory-card.json'])
    N=card['blocks'];term=card['terminal_crc32'];sha=card['archive_sha256']
    frags=sorted(n for n in fd if n.startswith('fragments/'))
    cands=[]  # (fragidx, ordinal, parent_tag, crc, plain)
    for fi,n in enumerate(frags):
        for ord_,pt,crc,plain in _ae_cand(fd[n]):
            cands.append((fi,ord_,pt,crc,plain))
    bykey=collections.defaultdict(list)
    for c in cands:bykey[(c[2],c[1])].append(c)  # (parent_tag,ordinal)
    import sys;sys.setrecursionlimit(10000)
    def dfs(pos,parent,used,acc,lastcrc):
        if pos==N:
            if lastcrc==term and hashlib.sha256(acc).hexdigest()==sha:return acc
            return None
        for c in bykey.get((parent,pos%8),()):
            if c[0] in used:continue
            r=dfs(pos+1,c[3]&255,used|{c[0]},acc+c[4],c[3])
            if r is not None:return r
        return None
    res=dfs(0,0,frozenset(),b'',None)
    assert res is not None,'archive chain not found'
    return res.decode('ascii')


def solve_factory(H,files):
    import functools
    d=json.loads(one(files));jobs=d['jobs'];nj=len(jobs);nm=d['machines']
    @functools.lru_cache(maxsize=None)
    def f(nextops,jr,mr):
        if all(nextops[j]==len(jobs[j]) for j in range(nj)):return max(jr)
        best=None
        for j in range(nj):
            if nextops[j]>=len(jobs[j]):continue
            m,dur=jobs[j][nextops[j]];start=max(jr[j],mr[m]);end=start+dur
            njr=list(jr);njr[j]=end;nmr=list(mr);nmr[m]=end
            nno=list(nextops);nno[j]+=1
            v=f(tuple(nno),tuple(njr),tuple(nmr))
            if best is None or v<best:best=v
        return best
    target=f((0,)*nj,(0,)*nj,(0,)*nm)
    # lex reconstruct
    nextops=[0]*nj;jr=[0]*nj;mr=[0]*nm;seq=[]
    for _ in range(sum(len(j) for j in jobs)):
        for j in range(nj):
            if nextops[j]>=len(jobs[j]):continue
            m,dur=jobs[j][nextops[j]];start=max(jr[j],mr[m]);end=start+dur
            njr=list(jr);njr[j]=end;nmr=list(mr);nmr[m]=end;nno=list(nextops);nno[j]+=1
            if f(tuple(nno),tuple(njr),tuple(nmr))==target:
                seq.append(j);jr=njr;mr=nmr;nextops=nno;break
    return "%d|%s"%(target,",".join(map(str,seq)))


def solve_rollback(H,files):
    d=json.loads(one(files))
    state={k:bytearray(bytes.fromhex(v)) for k,v in d['initial'].items()}
    snaps={}
    for e in sorted(d['journal'],key=lambda x:x[0]):
        op=e[1]
        if op=='xor':
            name,off,hx=e[2],e[3],e[4];data=state[name]
            for i,b in enumerate(bytes.fromhex(hx)):data[off+i]^=b
        elif op=='checkpoint':
            snaps[e[2]]={k:bytearray(v) for k,v in state.items()}
        elif op=='rollback':
            state={k:bytearray(v) for k,v in snaps[e[2]].items()}
        elif op=='rename':
            state[e[3]]=state.pop(e[2])
        else:raise SystemExit('rollback op '+op)
    return bytes(state[d['target']]).hex()


def solve_delta_log(H,files):
    d=json.loads(one(files));groups=collections.defaultdict(list)
    for seq,key,sp,stored,crc in d['rows']:groups[seq].append((key,sp,stored,crc))
    out=bytearray()
    for seq in sorted(groups):
        reps=groups[seq];n=len(reps[0][2])
        nd=[]
        for i in range(n):
            nd.append(collections.Counter((key^stored[i]) for key,sp,stored,crc in reps).most_common(1)[0][0])
        p0=collections.Counter(((key^stored[0])^sp) for key,sp,stored,crc in reps).most_common(1)[0][0]
        plain=[p0]
        for i in range(1,n):plain.append(plain[-1]^nd[i])
        crc=collections.Counter(c for *_,c in reps).most_common(1)[0][0]
        assert (binascii.crc32(bytes(plain))&0xffffffff)==crc,'delta crc seq %d'%seq
        out.extend(plain)
    return bytes(out).decode('ascii')

import sys
sys.setrecursionlimit(100000)
comp={'A':'T','T':'A','C':'G','G':'C'}
def rc(s):return ''.join(comp[c] for c in reversed(s))
def canon(s):return min(s,rc(s))
def _cb_solve(fd):
    d=json.loads(fd['short-reads.json']);br=json.loads(fd['paired-reads.json'])['bridges']
    depth=d['nominal_depth'];L=d['length'];anchor=d['anchor']
    cnt=collections.Counter(canon(r) for r in d['reads'])
    mult={k:round(v/depth) for k,v in cnt.items()};mult={k:v for k,v in mult.items() if v>0}
    assert sum(mult.values())==L
    # oriented prefix index: prefix16 -> list of oriented kmers whose canon in mult
    bypre=collections.defaultdict(list)
    for k in mult:
        for o in set((k,rc(k))):
            bypre[o[:16]].append(o)
    # bridge triggers: list of (trigA,partA, trigB,partB) each bridge: one of the two must appear
    bridges=[]
    for b in br:
        l,r=b['left'],b['right'];bridges.append(((l,r),(rc(r),rc(l))))
    start=anchor
    rem=dict(mult)
    # DFS collecting closing circuits
    sols=[]
    NODES=[0];CAP=4000000
    def dfs(cur,remcanon,walk):
        if NODES[0]>CAP:return
        NODES[0]+=1
        if len(sols)>=200000:return
        if len(walk)==L:
            if cur[1:]==start[:16]:sols.append(list(walk))
            return
        need=cur[1:]
        for o in bypre.get(need,()):
            c=canon(o)
            if remcanon.get(c,0)>0:
                remcanon[c]-=1;walk.append(o)
                dfs(o,remcanon,walk)
                walk.pop();remcanon[c]+=1

    rem2=dict(mult);rem2[canon(start)]-=1
    dfs(start,rem2,[start])
    # filter by bridges
    def wins_ok(walk):
        idx=collections.defaultdict(list)
        for t,w in enumerate(walk):idx[w].append(t)
        for (tA,pA),(tB,pB) in bridges:
            ok=False
            for t in idx.get(tA,()):
                if walk[(t+55)%L]==pA:ok=True;break
            if not ok:
                for t in idx.get(tB,()):
                    if walk[(t+55)%L]==pB:ok=True;break
            if not ok:return False
        return True
    for w in sols:
        if wins_ok(w):
            S=''.join(x[0] for x in w);return S
    return None


def solve_circular_bloom(H,files):
    fd={n:b for n,b in files}
    fd={n:(b.decode() if isinstance(b,bytes) else b) for n,b in fd.items()}
    S=_cb_solve(fd)
    assert S is not None,'circular bloom no bridge-consistent assembly'
    return S


def solve_alignment(H,files):
    d=json.loads(one(files));A=d['first'];B=d['second'];sub=d['substitution'];dele=d['deletion'];ins=d['insertion']
    n=len(A);m=len(B);INF=float('inf')
    dp=[[INF]*(m+1) for _ in range(n+1)];dp[n][m]=0
    for i in range(n,-1,-1):
        for j in range(m,-1,-1):
            if i==n and j==m:continue
            best=INF
            if i<n:best=min(best,dele[A[i]]+dp[i+1][j])
            if j<m:best=min(best,ins[B[j]]+dp[i][j+1])
            if i<n and j<m:best=min(best,sub[A[i]][B[j]]+dp[i+1][j+1])
            dp[i][j]=best
    i=j=0;ops=[]
    while i<n or j<m:
        # try D,I,M in lex order
        if i<n and dele[A[i]]+dp[i+1][j]==dp[i][j]:ops.append('D');i+=1
        elif j<m and ins[B[j]]+dp[i][j+1]==dp[i][j]:ops.append('I');j+=1
        else:ops.append('M');i+=1;j+=1
    return "%d|%s"%(dp[0][0],''.join(ops))


def solve_drifted_clocks(H,files):
    from fractions import Fraction as F
    from math import isqrt
    import itertools,collections
    d=json.loads(one(files));tp=d['tie_points']
    bych=collections.defaultdict(list)
    for chn,u,l in tp:bych[chn].append((u,l))
    models={}
    for chn,pts in bych.items():
        best=(-1,None)
        for p3 in itertools.combinations(pts,3):
            A=[[u*u,u,1] for u,l in p3];b=[l for u,l in p3]
            sol=_solve_lin(A,b)
            if sol is None:continue
            a_,b_,c_=sol
            if a_.denominator!=1 or b_.denominator!=1 or c_.denominator!=1:continue
            a_,b_,c_=int(a_),int(b_),int(c_)
            if a_<=0:continue
            inl=sum(1 for u,l in pts if a_*u*u+b_*u+c_==l)
            if inl>best[0]:best=(inl,(a_,b_,c_))
        models[chn]=best[1]
    out=[]
    for chn,L in d['targets']:
        a_,b_,c_=models[chn];disc=b_*b_-4*a_*(c_-L);s=isqrt(disc)
        assert s*s==disc;u=(-b_+s)
        assert u%(2*a_)==0;u//=(2*a_);assert 0<=u<100000
        out.append(str(u))
    return ",".join(out)


def solve_residue_chronicle(H,files):
    import itertools
    fd={n:json.loads(b) for n,b in files}
    cal=fd['channel-calibration.json'];cap=fd['captures.json']
    capd={r['channel']:r['captured'] for r in cap['records']}
    chans=[]
    for ch in cal['channels']:
        p=ch['modulus'];tv=ch['test_vectors'];best=(-1,None,None)
        for (x1,r1),(x2,r2) in itertools.combinations(tv,2):
            if (x1-x2)%p==0:continue
            g=((r1-r2)*pow((x1-x2)%p,-1,p))%p
            if g==0:continue
            b=(r1-g*x1)%p
            inl=sum(1 for x,r in tv if (g*x+b)%p==r%p)
            if inl>best[0]:best=(inl,g,b)
        g,b=best[1],best[2];n=(pow(g,-1,p)*(capd[ch['channel']]-b))%p
        chans.append((ch['channel'],p,n))
    sha=cap['sha256'];nf=cap['faults']
    def crt(items):
        N=0;M=1
        for n,p in items:
            N=N+M*(((n-N)*pow(M,-1,p))%p);M*=p
        return N,M
    for bad in itertools.combinations(range(len(chans)),nf):
        good=[(chans[i][2],chans[i][1]) for i in range(len(chans)) if i not in bad]
        N,M=crt(good)
        if N<(1<<150) and hashlib.sha256(N.to_bytes(19,'big')).hexdigest()==sha:
            return "%d|%s"%(N,",".join(sorted(chans[i][0] for i in bad)))
    raise SystemExit('residue: no solution')


def solve_differential_stream(H,files):
    fd=dict(files);card=json.loads(fd['card.json'])
    valid={}  # (seq,prev_crc) -> (crc, plain)
    for n,b in files:
        if not n.endswith('.dat'):continue
        if len(b)<12:continue
        seq=int.from_bytes(b[0:2],'big');pc=int.from_bytes(b[2:6],'big')
        plen=int.from_bytes(b[6:8],'big');crc=int.from_bytes(b[8:12],'big');payload=b[12:12+plen]
        if len(payload)!=plen:continue
        key=(pc^(seq*41))&255;prev=0;plain=bytearray()
        for s in payload:p=s^key^prev;plain.append(p);prev=p
        if (binascii.crc32(plain)&0xffffffff)==crc:valid[(seq,pc)]=(crc,bytes(plain))
    out=bytearray();seq=0;pc=0
    while (seq,pc) in valid:
        crc,plain=valid[(seq,pc)];out.extend(plain);pc=crc;seq+=1
    assert pc==card['terminal_crc'],'diff terminal crc'
    out=bytes(out[:card['size']])
    assert hashlib.sha256(out).hexdigest()==card['archive_sha256'],'diff sha'
    return out[256:256+48].decode('ascii')


def solve_adjacent_powers(H,files):
    d=json.loads(one(files));p={}
    for row in d['probes']:p[row[1]]=row[2]
    pinv={v:k for k,v in p.items()}
    t=d['target'];t=t if isinstance(t,list) else [t]
    return ",".join(str(pinv[y]) for y in t)


def solve_sable(H,files):
    d=json.loads(one(files));ex=d['examples']
    ORDER={'present':('S','O','V'),'future':('V','S','O'),'past':('O','V','S')}
    TEN={'um':'present','es':'future','ak':'past'};NUM={'il':'one','or':'many'}
    noun={};verb={}
    for e in ex:
        w=e['utterance'].split();g=e['gloss'];order=ORDER[g[5]];r2w={order[i]:w[i] for i in range(3)}
        if g[2]!='?':verb[r2w['V'][:-2]]=g[2]
        if g[0]!='?':noun[r2w['S'][2:-2]]=g[0]
        if g[3]!='?':noun[r2w['O'][2:-2]]=g[3]
    def decode(utt):
        w=utt.split();vi=[i for i in range(3) if w[i][-2:] in TEN][0];tense=TEN[w[vi][-2:]]
        order=ORDER[tense];r2w={order[i]:w[i] for i in range(3)}
        sw=r2w['S'];ow=r2w['O']
        return '-'.join([noun[sw[2:-2]],NUM[sw[-2:]],verb[r2w['V'][:-2]],noun[ow[2:-2]],NUM[ow[-2:]],tense])
    return '|'.join(decode(q) for q in d['queries'])


def solve_numbered_shares(H,files):
    import random
    d=json.loads(one(files));p=d['p'];shares=d['shares']
    xmap={(x*x+17*x+9)%p:x for x in range(1,101)}
    rows=[]
    for a,b,v in shares:
        if a in xmap:rows.append((xmap[a],v))
    deg=11;nc=deg+1;rnd=random.Random(7);best=(-1,None)
    for _ in range(800):
        sub=rnd.sample(rows,nc)
        A=[[pow(x,j,p) for j in range(nc)] for x,v in sub];y=[v for x,v in sub]
        sol=_gauss_mod(A,y,p)
        if sol is None:continue
        inl=sum(1 for x,v in rows if sum(sol[j]*pow(x,j,p) for j in range(nc))%p==v%p)
        if inl>best[0]:best=(inl,sol)
        if inl>=len(rows)-9:break
    sol=best[1]
    return ",".join(str(c%p) for c in sol)


def solve_carved(H,files):
    import base64
    d=json.loads(one(files));blob=base64.b64decode(d['image']);term=bytes.fromhex(d['terminal'])
    MK=bytes.fromhex('9d5352');recs=collections.defaultdict(list)
    i=0
    while True:
        i=blob.find(MK,i)
        if i<0:break
        o=i+3
        try:
            seq=blob[o:o+2];nonce=blob[o+2:o+6];parent=blob[o+6:o+22];plen=blob[o+22]
            body=blob[o+23:o+23+plen];digest=blob[o+23+plen:o+23+plen+16];crc=blob[o+23+plen+16:o+23+plen+20]
            hashed=blob[o:o+23+plen]  # sequence through payload
            if len(digest)==16 and len(crc)==4 and hashlib.sha256(hashed).digest()[:16]==digest:
                covered=blob[o:o+23+plen+16]  # sequence through digest
                if (binascii.crc32(covered)&0xffffffff)==int.from_bytes(crc,'big'):
                    recs[bytes(parent)].append((bytes(digest),bytes(body)))
        except Exception:pass
        i+=1
    def dfs(parent,acc,seen):
        for digest,body in recs.get(parent,()):
            if digest in seen:continue
            if digest==term:return acc+body
            r=dfs(digest,acc+body,seen|{digest})
            if r is not None:return r
        return None
    res=dfs(b'\x00'*16,b'',frozenset())
    assert res is not None,'carved chain'
    return res.decode('ascii')


def solve_erasure_rows(H,files):
    d=json.loads(one(files));p=d['p'];cal=dict((l,x) for l,x in d['lane_calibration'])
    stripes=collections.defaultdict(list)
    for st,lane,val in d['packets']:stripes[st].append((cal[lane],val))
    out=bytearray()
    for st in sorted(stripes):
        pts=stripes[st][:6]
        A=[[pow(x,j,p) for j in range(6)] for x,v in pts];y=[v for x,v in pts]
        sol=_gauss_mod(A,y,p)
        out.extend(c%p for c in sol)
    return bytes(out).decode('ascii')


def solve_masked_parity(H,files):
    d=json.loads(one(files));probes=d['probes'];W=7
    perm=[0]*W;mask=[0]*W
    for k in range(W):
        best=(-1,0,0)
        for s in range(W):
            cnt=collections.Counter((exp[k]^orig[s]) for orig,exp in probes)
            m,c=cnt.most_common(1)[0]
            if c>best[0]:best=(c,s,m)
        perm[k]=best[1];mask[k]=best[2]
    out=bytearray()
    for row in d['target']:
        orig=[None]*W
        for k in range(W):
            if row[k] is not None:orig[perm[k]]=row[k]^mask[k]
        miss=[i for i in range(W) if orig[i] is None]
        assert len(miss)==1;u=miss[0]
        if u==6:orig[6]=0
        for i in range(6):
            if i!=u and orig[i] is not None:pass
        if u==6:
            v=0
            for i in range(6):v^=orig[i]
            orig[6]=v
        else:
            v=orig[6]
            for i in range(6):
                if i!=u:v^=orig[i]
            orig[u]=v
        out.extend(orig[0:6])
    return bytes(out).decode('ascii')


def solve_drift(H,files):
    d=json.loads(one(files));gains=d['gain_options'];pb=d['step_period_bounds'];bad=d['bad_per_device']
    cals=collections.defaultdict(list)
    for c in d['calibration']:cals[c['device']].append((c['reference'],c['raw']))
    params={}
    for dev,pts in cals.items():
        found=None
        for g in gains:
            for per in range(pb[0],pb[1]+1):
                cnt=collections.Counter(raw-g*t-(t//per) for t,raw in pts)
                b,c=cnt.most_common(1)[0]
                if c>=len(pts)-bad:found=(g,b,per);break
            if found:break
        params[dev]=found
    def invert(dev,raw):
        g,b,per=params[dev];R=raw-b
        t0=R*per//(g*per+1)
        for t in range(max(0,t0-3*per-5),t0+3*per+5):
            if g*t+(t//per)==R:return t
        raise SystemExit('drift invert %s %d'%(dev,raw))
    evs=[(invert(e['device'],e['raw']),e['id']) for e in d['events']]
    evs.sort()
    ids=",".join(i for t,i in evs)
    cal=";".join("%s:%d,%d,%d"%(dev,params[dev][0],params[dev][1],params[dev][2]) for dev in sorted(params))
    return ids+"|"+cal


def _pnorm(a,p):
    a=[x%p for x in a]
    while len(a)>1 and a[-1]==0:a.pop()
    return a
def _pdivmod(a,b,p):
    a=_pnorm(a[:],p);b=_pnorm(b[:],p);q=[0]*(max(0,len(a)-len(b)+1))
    binv=pow(b[-1],-1,p)
    while len(a)>=len(b) and not(len(a)==1 and a[0]==0):
        d=len(a)-len(b);c=(a[-1]*binv)%p;q[d]=c
        for i in range(len(b)):a[d+i]=(a[d+i]-c*b[i])%p
        a=_pnorm(a,p)
        if len(a)==1 and a[0]==0:break
    return _pnorm(q,p),_pnorm(a,p)
def _pgcd(a,b,p):
    a=_pnorm(a[:],p);b=_pnorm(b[:],p)
    while not(len(b)==1 and b[0]==0):
        _,r=_pdivmod(a,b,p);a,b=b,r
    inv=pow(a[-1],-1,p);return [ (x*inv)%p for x in a]
def _nullvec(M,ncol,p):
    M=[[x%p for x in row] for row in M];nr=len(M);r=0;piv=[]
    where=[-1]*ncol
    for c in range(ncol):
        pr=next((i for i in range(r,nr) if M[i][c]%p),None)
        if pr is None:continue
        M[r],M[pr]=M[pr],M[r];inv=pow(M[r][c],-1,p);M[r]=[(x*inv)%p for x in M[r]]
        for i in range(nr):
            if i!=r and M[i][c]:
                f=M[i][c];M[i]=[(M[i][k]-f*M[r][k])%p for k in range(ncol)]
        where[c]=r;r+=1
        if r==nr:break
    free=next((c for c in range(ncol) if where[c]==-1),None)
    x=[0]*ncol;x[free]=1
    for c in range(ncol):
        if where[c]!=-1:x[c]=(-M[where[c]][free])%p
    return x
def solve_rational(H,files):
    d=json.loads(one(files));p=d['prime'];dn=d['numerator_degree'];dd=d['denominator_degree'];t=d['faults']
    rows=d['rows']
    # P deg dn+t (coeffs 0..dn+t), Q deg dd+t
    np_=dn+t+1;nq=dd+t+1;ncol=np_+nq
    M=[]
    for x,y in rows:
        row=[0]*ncol
        # -P(x): -x^k for k in 0..np_-1
        xk=1
        for k in range(np_):row[k]=(-xk)%p;xk=(xk*x)%p
        # y*Q(x): y*x^j for j
        xk=1
        for j in range(nq):row[np_+j]=(y*xk)%p;xk=(xk*x)%p
        M.append(row)
    sol=_nullvec(M,ncol,p)
    Pco=_pnorm(sol[:np_],p);Qco=_pnorm(sol[np_:],p)
    E=_pgcd(Pco,Qco,p)
    N,_=_pdivmod(Pco,E,p);D,_=_pdivmod(Qco,E,p)
    inv=pow(D[-1],-1,p);D=[(c*inv)%p for c in D];N=[(c*inv)%p for c in N]
    N=_pnorm(N+[0]*(dn+1-len(N)),p) if len(N)<dn+1 else N
    while len(N)<dn+1:N.append(0)
    while len(D)<dd+1:D.append(0)
    def ev(poly,x):
        r=0
        for c in reversed(poly):r=(r*x+c)%p
        return r
    corrupt=sorted(x for x,y in rows if (y*ev(D,x)-ev(N,x))%p!=0)
    return ",".join(str(c%p) for c in N[:dn+1])+"|"+",".join(str(c%p) for c in D[:dd+1])+"|"+",".join(map(str,corrupt))


def solve_cargo(H,files):
    d=json.loads(one(files));w=d['weights'];cap=d['capacity'];n=len(w)
    inc=[[False]*n for _ in range(n)]
    for a,b in d['incompatibilities']:inc[a][b]=inc[b][a]=True
    def ok(bin_items,i):
        return all(not inc[i][j] for j in bin_items)
    # min bins
    best=[n+1]
    def dfs_min(i,bins):
        if len(bins)>=best[0]:return
        if i==n:best[0]=min(best[0],len(bins));return
        for b in bins:
            if b[1]+w[i]<=cap and ok(b[0],i):
                b[0].append(i);b[1]+=w[i];dfs_min(i+1,bins);b[0].pop();b[1]-=w[i]
        bins.append([[i],w[i]]);dfs_min(i+1,bins);bins.pop()
    dfs_min(0,[]);K=best[0]
    # enumerate exactly K, lex-min canonical
    bestcan=[None]
    def canon(bins):
        cs=sorted(sorted(b[0]) for b in bins)
        return cs
    def dfs(i,bins):
        if len(bins)>K:return
        if i==n:
            if len(bins)==K:
                c=canon(bins)
                if bestcan[0] is None or c<bestcan[0]:bestcan[0]=c
            return
        for b in bins:
            if b[1]+w[i]<=cap and ok(b[0],i):
                b[0].append(i);b[1]+=w[i];dfs(i+1,bins);b[0].pop();b[1]-=w[i]
        if len(bins)<K:
            bins.append([[i],w[i]]);dfs(i+1,bins);bins.pop()
    dfs(0,[])
    cont=";".join(",".join(map(str,c)) for c in bestcan[0])
    return "%d|%s"%(K,cont)


def solve_parities(H,files):
    d=json.loads(one(files));N=d['width']*d['width']
    rows=[]
    for k,v in d['known'].items():rows.append([1<<int(k),v&1])
    for pr in d['parities']:
        mm=0
        for c in pr['cells']:mm^=(1<<c)
        rows.append([mm,pr['parity']&1])
    r=0
    for c in range(N):
        piv=next((i for i in range(r,len(rows)) if (rows[i][0]>>c)&1),None)
        if piv is None:continue
        rows[r],rows[piv]=rows[piv],rows[r]
        for j in range(len(rows)):
            if j!=r and (rows[j][0]>>c)&1:
                rows[j][0]^=rows[r][0];rows[j][1]^=rows[r][1]
        r+=1
    x=0
    for mask,rhs in rows:
        if mask and (mask&(mask-1))==0:  # single bit
            b=mask.bit_length()-1
            if rhs:x|=(1<<b)
    bits=''.join(str((x>>i)&1) for i in range(N))
    assert (binascii.crc32(bits.encode())&0xffffffff)==d['checksum'],'parity crc'
    return bits


def solve_textile(H,files):
    bn={n:b for n,b in files};import struct
    cal=json.loads(bn['codec-calibration.json']);card=json.loads(bn['archive-card.json'])
    tab=[0]*95
    for x in cal['witnesses']:tab[x['index']]=collections.Counter(x['observations']).most_common(1)[0][0]
    def mtf(idxs):
        t=tab[:];out=bytearray()
        for i in idxs:
            c=t[i];out.append(c);del t[i];t.insert(0,c)
        return bytes(out)
    def ibwt(L,pr):
        n=len(L);occ=[0]*n;cnt={}
        for i,c in enumerate(L):occ[i]=cnt.get(c,0);cnt[c]=occ[i]+1
        C={};t=0
        for c in sorted(cnt):C[c]=t;t+=cnt[c]
        lf=[C[L[i]]+occ[i] for i in range(n)]
        res=bytearray(n);j=pr
        for i in range(n-1,-1,-1):res[i]=L[j];j=lf[j]
        return bytes(res)
    def dec(b):
        crc,size,prev=struct.unpack('>IHB',b[:7]);rs=b[7:]
        if len(rs)%2:return None
        idxs=[]
        for i in range(0,len(rs),2):
            if rs[i]==0 or rs[i+1]>=95:return None
            idxs+=[rs[i+1]]*rs[i]
        if len(idxs)!=size:return None
        L=mtf(idxs)
        for p in range(size):
            pt=ibwt(L,p)
            if (binascii.crc32(pt)&0xffffffff)==crc and pt[2:3]==b'|' and pt[:2].isdigit():return crc,prev,pt
        return None
    pts={};prevs=collections.defaultdict(set)
    for n in bn:
        if not n.startswith('weaves/'):continue
        r=dec(bn[n])
        if r:pts[int(r[2][:2])]=(r[0],r[2]);prevs[int(r[2][:2])].add(r[1])
    assert sorted(pts)==list(range(16)),'textile chunks'
    for k in range(1,16):assert (pts[k-1][0]&0xff) in prevs[k],'textile chain'
    assert pts[15][0]==card['terminal_crc32'],'textile terminal'
    msg=''.join(pts[k][1][3:].decode() for k in range(16))
    assert hashlib.sha256(msg.encode()).hexdigest()==card['archive_sha256'],'textile archive'
    return msg


def solve_fractional(H,files):
    from fractions import Fraction
    d=json.loads(one(files));al=d['alphabet'];w=d['weights'];total=sum(w)
    cum=[0]
    for x in w:cum.append(cum[-1]+x)
    tag=Fraction(int(d['tag_hex'],16),1<<d['denominator_power'])
    lo=Fraction(0);hi=Fraction(1);out=[]
    for _ in range(d['length']):
        width=hi-lo;val=(tag-lo)*total/width
        s=next(i for i in range(len(al)) if cum[i]<=val<cum[i+1])
        out.append(al[s]);hi=lo+width*Fraction(cum[s+1],total);lo=lo+width*Fraction(cum[s],total)
    msg=''.join(out)
    assert (binascii.crc32(msg.encode())&0xffffffff)==d['crc32'],'fractional crc'
    return msg


def solve_morgue(H,files):
    import struct,itertools
    bn={n:b for n,b in files};card=json.loads(bn['rack-card.json'])
    p=card['field']
    groups=collections.defaultdict(list)
    for k in bn:
        if not k.startswith('shards/'):continue
        b=bn[k];groups[b[:10]].append((b[10],list(struct.unpack('>20H',b[11:51])),k.split('/')[1].replace('.bin','')))
    def interp(pts):
        A=[[pow(x,j,p) for j in range(8)] for x,v in pts];return _gauss_mod(A,[v for x,v in pts],p)
    def ev(c,x):return sum(c[j]*pow(x,j,p) for j in range(8))%p
    results={};bad=[]
    for tag,lst in groups.items():
        col0=[(x,res[0]) for x,res,_ in lst];good=None
        for i,j in itertools.combinations(range(len(lst)),2):
            rem=[k for k in range(len(lst)) if k not in(i,j)]
            c=interp([col0[k] for k in rem[:8]])
            if all(ev(c,col0[k][0])==col0[k][1] for k in rem):good=rem;badpair=(i,j);break
        bad+=[lst[i][2] for i in badpair]
        rows=[interp([(lst[k][0],lst[k][1][col]) for k in good][:8]) for col in range(20)]
        data=bytearray()
        for i in range(8):
            for col in range(20):data.append(rows[col][i]%p)
        idx=data[0];ln=data[1];text=data[2:2+ln];crc=struct.unpack('>I',data[2+ln:6+ln])[0]
        assert (binascii.crc32(bytes(data[0:2+ln]))&0xffffffff)==crc,'morgue crc'
        results[idx]=text.decode('ascii')
    msg=''.join(results[i] for i in sorted(results))
    return msg+'|'+','.join(sorted(bad))

SOLVERS={'Phase Mesh':solve_phase_mesh,'Fragment Pool':solve_fragment_pool,
 'Causal Order':solve_causal_order,'Twofold Inventory':solve_twofold,
 'Scarred Inscription':solve_scarred,'Lane Permutation':solve_lane_perm,'Perspective Survey':solve_perspective,'Unglossed Register':solve_unglossed,'Red Dispatch: Shared Rig':solve_red_dispatch,'Trellis Echo':solve_trellis_echo,'Fragmented Seating':solve_seating,'Hidden Dendrite':solve_dendrite,'Affine Transport':solve_affine,'Composite Register':solve_composite,'Sheared Codebook':solve_sheared,'Binary Lattice':solve_binary_lattice,'Archive of Echoes: Broken Directory':solve_archive_echoes,'Factory Interlock':solve_factory,'Directory Rollback':solve_rollback,'Redundant Delta Log':solve_delta_log,'Circular Bloom: Repeated Islands':solve_circular_bloom,'Sequence Alignment':solve_alignment,'Drifted Public Clocks':solve_drifted_clocks,'Residue Chronicle':solve_residue_chronicle,'Differential Stream':solve_differential_stream,'Adjacent Powers':solve_adjacent_powers,'Sable Grammar: Fractured Dialects':solve_sable,'Numbered Shares':solve_numbered_shares,'Carved Record Trail':solve_carved,'Anonymous Erasure Rows':solve_erasure_rows,'Masked Parity Volume':solve_masked_parity,'Drift Register':solve_drift,'Rational Refraction':solve_rational,'Sealed Cargo':solve_cargo,'Unwritten Parities':solve_parities,'Textile Codec':solve_textile,'Fractional Press':solve_fractional,'Stripe Morgue':solve_morgue}

import os
def main(maxseq=20):
    P=load_parts();previous=DISP;start=1
    os.makedirs('cache',exist_ok=True)
    for s in range(maxseq,1,-1):
        if os.path.exists('cache/prev_%d.bin'%s):
            previous=open('cache/prev_%d.bin'%s,'rb').read();start=s;break
    for seq in range(start,maxseq+1):
        try:blob=decrypt(seq,P[seq],previous)
        except Exception as e:print('seq',seq,'DECRYPT FAIL',e);return
        if b'BYPASS_CTF{' in blob:
            i=blob.index(b'BYPASS_CTF{');print('*** FLAG batch',seq,blob[i:i+100]);return
        blocks=parse_blocks(blob);answers=[]
        for H,fl in blocks:
            rec=H['record']
            if rec not in SOLVERS:
                print('seq',seq,'UNKNOWN',rec,'files',[n for n,_ in fl]);print(H['specification']);return
            answers.append(chk(SOLVERS[rec](H,fl),H))
        print('seq',seq,[H['record'] for H,_ in blocks],'OK')
        previous='\n'.join(answers).encode();open('cache/prev_%d.bin'%(seq+1),'wb').write(previous)
    print('done',maxseq)
main()
