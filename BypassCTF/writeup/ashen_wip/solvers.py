"""Per-record solvers for Ashen Testament. Each: fn(spec:str, members:dict[str,bytes], raw_spec:dict) -> answer str.
REGISTRY maps record title -> solver. Reuse jasuskixd puzzle types across layers."""
import io, wave, json, zlib, struct, hashlib, glob
import numpy as np

# ---------- Phantom Choir: Detuned Pilot (differential-stereo DTMF) ----------
def solve_phantom_choir(spec, members, raw_spec):
    card=json.loads(members['receiver-card.json'])
    ALPHA=card['alphabet']; LOW=card['low_nominal_hz']; HIGH=card['high_nominal_hz']
    SYNC=card['sync']; NPAY=card['payload_symbols']; NPILOT=card['nominal_pilot_samples']
    START_IV=card['start_interval']
    def wav(b):
        w=wave.open(io.BytesIO(b),'rb'); sr=w.getframerate()
        a=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels()).astype(float)
        return sr,a
    sr,pa=wav(members['pilot.wav']); _,ra=wav(members['receiver.wav'])
    Pd=pa[:,0]-pa[:,1]; S=ra[:,0]-ra[:,1]
    # factor from pilot bursts
    e=np.abs(Pd); thr=e.max()*0.05; on=e>thr; runs=[]; i=0
    while i<len(on):
        if on[i]:
            j=i
            while j<len(on) and on[j]: j+=1
            if j-i>20: runs.append(j-i)
            i=j
        else: i+=1
    factor=float(np.mean([runs[k]/NPILOT[k] for k in range(2)]))
    d0,d1=int(round(NPILOT[0]*factor)),int(round(NPILOT[1]*factor))
    freqs=[f/factor for f in LOW]+[f/factor for f in HIGH]
    Nn=len(S); t=np.arange(Nn)
    cs=np.zeros((len(freqs),Nn+1),complex)
    for k,f in enumerate(freqs):
        cs[k,1:]=np.cumsum(np.exp(-1j*2*np.pi*f/sr*t)*S)
    def we(k,a,b): return cs[k,b]-cs[k,a]
    def dw(a,b):
        lo=[abs(we(k,a,b)) for k in range(4)]; hi=[abs(we(k,a,b)) for k in range(4,len(freqs))]
        li=int(np.argmax(lo)); hii=int(np.argmax(hi))
        sl=sorted(lo)[::-1]; sh=sorted(hi)[::-1]
        return ALPHA[li*8+hii], min(sl[0]/(sl[1]+1e-9),sh[0]/(sh[1]+1e-9))
    NSYM=len(SYNC)+NPAY+7
    def pos(t0,parity):
        p=t0;P=[]
        for kk in range(NSYM):
            dur=d0 if (kk+parity)%2==0 else d1
            if p+dur>Nn: return None
            tr=int(dur*0.12); P.append((p+tr,p+dur-tr)); p+=dur
        return P
    best=None
    for parity in (0,1):
        for t0 in range(START_IV[0],START_IV[1]+1):
            P=pos(t0,parity)
            if not P: continue
            mm=9e9; ok=True
            for kk in range(len(SYNC)):
                ch,marg=dw(*P[kk])
                if ch!=SYNC[kk]: ok=False; break
                mm=min(mm,marg)
            if ok and (best is None or mm>best[1]): best=(P,mm)
    P=best[0]
    full=''.join(dw(*P[kk])[0] for kk in range(NSYM))
    msg=full[len(SYNC):len(SYNC)+NPAY]; crcdig=full[len(SYNC)+NPAY:]
    val=0
    for ch in crcdig: val=val*32+ALPHA.index(ch)
    assert (val&0xffffffff)==(zlib.crc32(msg.encode())&0xffffffff), "choir CRC mismatch: %s"%msg
    return msg

# ---------- Archive of Echoes: Broken Directory (block-chain reconstruction) ----------
def solve_archive_echoes(spec, members, raw_spec):
    card=json.loads(members['directory-card.json'])
    N=card['blocks']; TERM=card['terminal_crc32']; ASHA=card['archive_sha256']
    def rle(pb,rev):
        out=bytearray()
        for i in range(0,len(pb)-1,2):
            a,b=pb[i],pb[i+1]
            cnt,val=(a,b) if rev=='A' else (b,a)
            if cnt==0: return None
            out.extend([val]*cnt)
        return bytes(out)
    def undelta(exp):
        out=bytearray(); prev=0
        for x in exp: p=x^prev; out.append(p); prev=p
        return bytes(out)
    def parse(raw):
        res=[]
        pt,ordn=raw[0],raw[1]; plen=struct.unpack('<H',raw[2:4])[0]; crc=struct.unpack('<I',raw[4:8])[0]
        if plen+8==len(raw): res.append(('A',pt,ordn,crc,raw[8:8+plen]))
        crcB=struct.unpack('>I',raw[0:4])[0]; ordnB=raw[4]; ptB=raw[5]; plenB=struct.unpack('>H',raw[6:8])[0]
        if plenB+8==len(raw): res.append(('B',ptB,ordnB,crcB,raw[8:8+plenB]))
        return res
    blocks=[]
    frags=[k for k in members if k.startswith('fragments/')]
    for fn in sorted(frags):
        raw=members[fn]
        for rev,pt,ordn,crc,payload in parse(raw):
            wb=(pt^(ordn*29))&255; dwb=bytes(c^wb for c in payload)
            exp=rle(dwb,rev)
            if exp is None: continue
            plain=undelta(exp)
            if zlib.crc32(plain)&0xffffffff==crc: blocks.append((pt,ordn,crc,plain))
    from collections import defaultdict
    idx=defaultdict(list)
    for b in blocks: idx[(b[0],b[1])].append(b)
    sol=[None]
    def dfs(p, pcl, chosen):
        if sol[0]: return
        if p==N:
            if chosen[-1][2]==TERM and hashlib.sha256(b''.join(c[3] for c in chosen)).hexdigest()==ASHA:
                sol[0]=list(chosen)
            return
        for b in idx.get((pcl,p%8),[]):
            chosen.append(b); dfs(p+1,b[2]&0xff,chosen); chosen.pop()
    dfs(0,0,[])
    assert sol[0], "archive chain not found"
    return b''.join(c[3] for c in sol[0]).decode()

# ---------- Fragmented Seating (constraint satisfaction, slots 0-9) ----------
def solve_fragmented_seating(spec, members, raw_spec):
    j=json.loads(members['seating.json']); names=j['names']; cons=j['constraints']
    order=sorted(names, key=lambda n:-sum(1 for c in cons if c['a']==n or c['b']==n))
    slot={}; used=[False]*10; sols=[]
    def bt(i):
        if len(sols)>1: return
        if i==len(order): sols.append(dict(slot)); return
        n=order[i]
        for p in range(10):
            if used[p]: continue
            slot[n]=p; used[p]=True; ok=True
            for c in cons:
                if c['a'] in slot and c['b'] in slot:
                    da=slot[c['a']]; db=slot[c['b']]; d=abs(da-db); v=c['value']; k=c['kind']
                    if k=='distance' and d!=v: ok=False;break
                    if k=='before' and not da<db: ok=False;break
                    if k=='parity' and d%2!=v: ok=False;break
                    if k=='gap' and d<v: ok=False;break   # gap = minimum absolute difference
            if ok: bt(i+1)
            del slot[n]; used[p]=False
    bt(0)
    assert len(sols)==1, "seating: %d solutions"%len(sols)
    out=[None]*10
    for n,p in sols[0].items(): out[p]=n
    return ','.join(out)

# ---------- Residue Mirror (CRT with root/tag disambiguation) ----------
def solve_residue_mirror(spec, members, raw_spec):
    from functools import reduce
    j=json.loads(members['observations.json']); rows=j['rows']; ASHA=j.get('answer_sha256')
    res=[]; mods=[]
    for p,S,P,a,b,qt,ct in rows:
        cands=[r for r in range(p)
               if (r*r-S*r+P)%p==0 and (a*r*r+b*r)%p==qt and (r*r*r+3*r+5)%p==ct]
        assert len(set(cands))==1, (p,cands)
        res.append(cands[0]); mods.append(p)
    M=reduce(lambda x,y:x*y,mods); v=0
    for r,m in zip(res,mods):
        Mi=M//m; v+=r*Mi*pow(Mi,-1,m)
    v%=M
    if ASHA: assert hashlib.sha256(str(v).encode()).hexdigest()==ASHA
    return str(v)

# ---------- Phase Mesh (robust phase inference over Z_p, majority vote) ----------
def solve_phase_mesh(spec, members, raw_spec):
    from collections import Counter
    j=json.loads(members['phase-mesh.json'])
    p=j['modulus']; anchor=j['anchor']; nodes=j['nodes']; readings=j['readings']; faults=j['faults']
    idx={n:i for i,n in enumerate(nodes)}; N=len(nodes)
    nb=[[] for _ in range(N)]
    for r in readings:
        a=idx[r['a']]; b=idx[r['b']]; dpp=r['delta']%p
        nb[a].append((b,dpp)); nb[b].append((a,(-dpp)%p))
    an=idx[anchor[0]]; av=anchor[1]%p
    phase=[0]*N; phase[an]=av
    for (v,add) in nb[an]: phase[v]=(av+add)%p
    for _ in range(200):
        changed=0
        for u in range(N):
            if u==an: continue
            v2=Counter()
            for (v,add) in nb[u]: v2[(phase[v]-add)%p]+=1
            best=v2.most_common(1)[0][0]
            if best!=phase[u]: phase[u]=best; changed+=1
        if changed==0: break
    alt=[r['id'] for r in readings if (phase[idx[r['b']]]-phase[idx[r['a']]])%p != r['delta']%p]
    assert len(alt)==faults, "phase mesh altered %d != %d"%(len(alt),faults)
    return ','.join(str(x) for x in phase)+'|'+','.join(sorted(alt))

# ---------- Threefold Budget (3D 0/1 knapsack, lex-min tie-break) ----------
def solve_threefold_budget(spec, members, raw_spec):
    j=json.loads(members['budgets.json']); items=j['items']; B=j['budgets']
    n=len(items); C=[it['costs'] for it in items]; V=[it['value'] for it in items]; IDs=[it['id'] for it in items]
    suf=[0]*(n+1)
    for i in range(n-1,-1,-1): suf[i]=suf[i+1]+V[i]
    best=[-1,None]
    def dfs(i,used,val,chosen):
        if val+suf[i]<best[0]: return
        if i==n:
            t=tuple(chosen)
            if val>best[0] or (val==best[0] and (best[1] is None or t<best[1])):
                best[0]=val; best[1]=t
            return
        nu=[used[k]+C[i][k] for k in range(3)]
        if all(nu[k]<=B[k] for k in range(3)): dfs(i+1,nu,val+V[i],chosen+[i])
        dfs(i+1,used,val,chosen)
    dfs(0,[0,0,0],0,[])
    sel=sorted(IDs[k] for k in best[1])
    return str(best[0])+'|'+','.join(sel)

# ---------- Meridian Ash: Broken Datum (2D datum recovery + beacon RANSAC) ----------
def solve_meridian_ash(spec, members, raw_spec):
    import itertools
    from collections import Counter
    from fractions import Fraction
    cp=json.loads(members['control-points.json']); sv=json.loads(members['surveys.json'])
    scales=cp['scales']; vpf=cp['valid_per_frame']; ties=cp['ties']
    stations=sv['stations']; LIM=sv['limit']; VR=sv['valid_ranges']
    mats=[(tag,sx,sy) for sx in(1,-1) for sy in(1,-1) for tag in('I','S')]
    def apply(m,l):
        tag,sx,sy=m; x,y=l
        return (sx*x,sy*y) if tag=='I' else (sx*y,sy*x)
    datum={}; corrupt_cp=[]
    for fr in sorted(set(t['frame'] for t in ties)):
        ft=[t for t in ties if t['frame']==fr]; found=None
        for m in mats:
            for s in scales:
                tc=Counter()
                for t in ft:
                    ax,ay=apply(m,t['local']); tc[(t['global'][0]-s*ax,t['global'][1]-s*ay)]+=1
                tt,cnt=tc.most_common(1)[0]
                if cnt>=vpf: found=(m,s,tt); break
            if found: break
        m,s,tt=found; datum[fr]=found
        for t in ft:
            ax,ay=apply(m,t['local'])
            if (t['global'][0]-s*ax,t['global'][1]-s*ay)!=tt: corrupt_cp.append(t['id'])
    G=[]
    for st in stations:
        m,s,tt=datum[st['frame']]; ax,ay=apply(m,st['local'])
        G.append((s*ax+tt[0],s*ay+tt[1],st['square_range'],st['id']))
    def row(a,b):
        xa,ya,ra,_=G[a]; xb,yb,rb,_=G[b]
        return (-2*(xa-xb),-2*(ya-yb),(ra-rb)-((xa*xa+ya*ya)-(xb*xb+yb*yb)))
    cand=Counter(); n=len(G)
    for i,j,k in itertools.combinations(range(n),3):
        a1,b1,c1=row(i,j); a2,b2,c2=row(i,k); det=a1*b2-a2*b1
        if det==0: continue
        Bx=Fraction(c1*b2-c2*b1,det); By=Fraction(a1*c2-a2*c1,det)
        if Bx.denominator!=1 or By.denominator!=1: continue
        if abs(Bx)>LIM or abs(By)>LIM: continue
        cand[(int(Bx),int(By))]+=1
    scored=[]
    for B,_ in cand.most_common(30):
        inl=[g[3] for g in G if (g[0]-B[0])**2+(g[1]-B[1])**2==g[2]]
        scored.append((len(inl),B,inl))
    scored.sort(key=lambda z:z[0],reverse=True)
    cnt,B,inl=scored[0]
    assert cnt==VR, "beacon inliers %d != %d"%(cnt,VR)
    corrupt_rng=sorted(g[3] for g in G if g[3] not in set(inl))
    return '%d,%d|%s|%s'%(B[0],B[1],','.join(sorted(corrupt_cp)),','.join(corrupt_rng))

# ---------- Overlapping Export (rotated fragment reassembly) ----------
def solve_overlapping_export(spec, members, raw_spec):
    j=json.loads(members['observations.json']); recs=j['records']; indices=j['indices']; ASHA=j.get('answer_sha256')
    L=101; W=16; src=[None]*L
    for start,rot,frag in recs:
        for jj in range(W):
            val=frag[(jj-rot)%W]; pos=(start+jj)%L
            assert src[pos] is None or src[pos]==val, "overlap conflict"
            src[pos]=val
    ans=','.join(str(src[i]) for i in indices)
    if ASHA: assert hashlib.sha256(ans.encode()).hexdigest()==ASHA
    return ans

# ---------- Reversible Loom (reversible 2nd-order CA, recover rule+offset+init) ----------
def solve_reversible_loom(spec, members, raw_spec):
    j=json.loads(members['loom.json']); W=j['width']; calib=j['calibration']; MS=j['main_steps']; ET=j['exported_terminal']
    def cell(row,i): return (row>>(i%W))&1
    def F(row,rule):
        out=0
        for i in range(W):
            if (rule>>(4*cell(row,i-1)+2*cell(row,i)+cell(row,i+1)))&1: out|=(1<<i)
        return out
    def step(A,B,rule): return (B,A^F(B,rule))
    def inv(A,B,rule): return (B^F(A,rule),A)
    def rotl(row,k):
        k%=W; out=0
        for i in range(W):
            if (row>>((i+k)%W))&1: out|=(1<<i)
        return out
    found=None
    for rule in range(256):
        off=None; ok=True
        for e in calib:
            A,B=e['initial']
            for _ in range(e['steps']): A,B=step(A,B,rule)
            ks={k for k in range(W) if rotl(A,k)==e['exported'][0] and rotl(B,k)==e['exported'][1]}
            off=ks if off is None else off&ks
            if not off: ok=False; break
        if ok and off: found=(rule,sorted(off)[0]); break
    rule,off=found
    A=rotl(ET[0],(W-off)%W); B=rotl(ET[1],(W-off)%W)
    for _ in range(MS): A,B=inv(A,B,rule)
    # export rotation uses opposite 'rotate-left' convention from our rotl: report W-off
    return "%d,%d,%d,%d"%(rule,(W-off)%W,A,B)

# ---------- Adjacent Powers (probe gives p(b)=c directly) ----------
def solve_adjacent_powers(spec, members, raw_spec):
    j=json.loads(members['observations.json']); probes=j['probes']; target=j['target']; ASHA=j.get('answer_sha256')
    p={}
    for x,b,c in probes: p[b]=c
    inv={v:k for k,v in p.items()}
    ans=','.join(str(inv[t]) for t in target)
    if ASHA: assert hashlib.sha256(ans.encode()).hexdigest()==ASHA
    return ans

# ---------- Feedback Alphabet (c[i]=m[i]+k[i%p]+a*c[i-1] mod 251, 1 bad cell) ----------
def solve_feedback_alphabet(spec, members, raw_spec):
    from collections import Counter
    j=json.loads(members['observations.json']); probes=j['probes']; target=j['target']; ASHA=j.get('answer_sha256')
    MOD=251; best=None
    for assign in (0,1):
        seqs=[(pr[assign],pr[1-assign]) for pr in probes]
        for p in range(5,11):
            for a in range(1,MOD):
                byres=[Counter() for _ in range(p)]
                for m,c in seqs:
                    for i in range(1,len(c)): byres[i%p][(c[i]-a*c[i-1]-m[i])%MOD]+=1
                inc=sum(sum(cc.values())-cc.most_common(1)[0][1] for cc in byres)
                if best is None or inc<best[0]:
                    best=(inc,assign,p,a,[cc.most_common(1)[0][0] for cc in byres])
    inc,assign,p,a,K=best
    seqs=[(pr[assign],pr[1-assign]) for pr in probes]; ainv=pow(a,-1,MOD)
    ivc=Counter()
    for m,c in seqs: ivc[((c[0]-m[0]-K[0])*ainv)%MOD]+=1
    IV=ivc.most_common(1)[0][0]
    out=[]
    for i,ci in enumerate(target):
        prev=IV if i==0 else target[i-1]
        out.append((ci-K[i%p]-a*prev)%MOD)
    msg=bytes(out)
    if ASHA: assert hashlib.sha256(msg).hexdigest()==ASHA
    return msg.decode()

# ---------- Frozen Recurrence (order-11 linear recurrence mod p, 1 bad/trace) ----------
def solve_frozen_recurrence(spec, members, raw_spec):
    import random
    j=json.loads(members['recurrence.json']); P=j['modulus']; R=j['order']
    traces=j['traces']; TS=j['terminal_seed']; FC=j['forecast_count']
    seeds=[t[:R] for t in traces]; post=[t[R:] for t in traces]
    def solve_lin(A,b):
        n=len(A); M=[row[:]+[b[i]] for i,row in enumerate(A)]
        for col in range(n):
            piv=next((r for r in range(col,n) if M[r][col]%P!=0),None)
            if piv is None: return None
            M[col],M[piv]=M[piv],M[col]; invp=pow(M[col][col],-1,P)
            M[col]=[(x*invp)%P for x in M[col]]
            for r in range(n):
                if r!=col and M[r][col]%P!=0:
                    f=M[r][col]; M[r]=[(M[r][k]-f*M[col][k])%P for k in range(n+1)]
        return [M[i][n]%P for i in range(n)]
    def forward(seed,coef,steps):
        s=list(seed); out=[]
        for _ in range(steps):
            nx=sum(coef[jj]*s[-1-jj] for jj in range(R))%P; out.append(nx); s.append(nx)
        return out
    def inliers(coef):
        return sum(1 for sd,po in zip(seeds,post)
                   if sum(1 for a,b in zip(forward(sd,coef,len(po)),po) if a!=b)==1)
    rows=[list(reversed(sd)) for sd in seeds]; tg=[po[0] for po in post]
    random.seed(1); best=None
    for _ in range(600):
        pick=random.sample(range(len(traces)),R)
        coef=solve_lin([rows[i] for i in pick],[tg[i] for i in pick])
        if coef is None: continue
        g=inliers(coef)
        if best is None or g>best[0]:
            best=(g,coef)
            if g==len(traces): break
    coef=best[1]
    fc=forward(TS,coef,FC)
    return ','.join(map(str,coef))+'|'+','.join(map(str,fc))

# ---------- Mutual Preference (stable matching, min cost then lex) ----------
def solve_mutual_preference(spec, members, raw_spec):
    from itertools import permutations
    j=json.loads(members['preferences.json'])
    LP=j['left_preferences']; RP=j['right_preferences']; COST=j['costs']; n=len(LP)
    rrank=[[0]*n for _ in range(n)]
    for r in range(n):
        for pos,l in enumerate(RP[r]): rrank[r][l]=pos
    def stable(match):
        partner_r=[0]*n
        for l in range(n): partner_r[match[l]]=l
        for l in range(n):
            r=match[l]
            for rp in LP[l]:
                if rp==r: break
                if rrank[rp][l]<rrank[rp][partner_r[rp]]: return False
        return True
    best=None
    for perm in permutations(range(n)):
        if stable(perm):
            key=(sum(COST[l][perm[l]] for l in range(n)),perm)
            if best is None or key<best: best=key
    c,perm=best
    return '%d|%s'%(c,','.join(map(str,perm)))

# ---------- Spectrum Card (learn tone codebook from training, decode main) ----------
def solve_spectrum_card(spec, members, raw_spec):
    c=json.loads(members['terminal-card.json'])
    TS=c['training_symbols']; NTS=c['nominal_training_samples']; CAND=c['nominal_frequency_candidates']
    ALPHA=c['alphabet']; SYNC=c['sync']; NPAY=c['payload_symbols']; DELTAS=c['actual_duration_delta_candidates']; SIV=c['start_interval']
    sr=8000
    def wav(b): return np.frombuffer(wave.open(io.BytesIO(b),'rb').readframes(10**9),'<i2').astype(float)
    tr=wav(members['training.wav']); M=wav(members['recording.wav'])
    dur=len(tr)/len(TS); factor=dur/NTS
    freqs=[f/factor for f in CAND]
    def pwr(x,f):
        t=np.arange(len(x)); return abs(np.sum(x*np.exp(-1j*2*np.pi*f/sr*t)))
    cb={}
    for i,sym in enumerate(TS):
        a=int(i*dur); b=int((i+1)*dur); w=tr[a:b]; m=len(w); t0=int(m*0.12); seg=w[t0:m-t0]
        ps=[pwr(seg,f) for f in freqs]
        o=sorted(sorted(range(len(freqs)),key=lambda k:-ps[k])[:2])
        cb[sym]=(CAND[o[0]],CAND[o[1]])
    fi={f:i for i,f in enumerate(CAND)}
    AL=list(ALPHA)
    loidx=np.array([fi[cb[ch][0]] for ch in AL]); hiidx=np.array([fi[cb[ch][1]] for ch in AL])
    Nn=len(M); t=np.arange(Nn)
    cs=np.zeros((len(freqs),Nn+1),complex)
    for k,f in enumerate(freqs): cs[k,1:]=np.cumsum(np.exp(-1j*2*np.pi*f/sr*t)*M)
    def detect(a,b):
        trr=int((b-a)*0.12); A=a+trr; B=b-trr
        p=np.abs(cs[:,B]-cs[:,A])
        sc=p[loidx]+p[hiidx]
        o=np.argsort(sc)[::-1]
        return AL[o[0]], sc[o[0]]/(sc[o[1]]+1e-9)
    NSYM=len(SYNC)+NPAY+7; Sbase=int(round(dur))
    def syncpos(parity,delta,S,t0):  # cheap 6-symbol sync check
        pos=t0
        for kk in range(len(SYNC)):
            d=S if (kk+parity)%2==0 else S+delta
            if pos+d>Nn: return False
            if detect(pos,pos+d)[0]!=SYNC[kk]: return False
            pos+=d
        return True
    def runall(parity,delta,S,t0):
        pos=t0; out=[]; mm=9e9
        for kk in range(NSYM):
            d=S if (kk+parity)%2==0 else S+delta
            if pos+d>Nn: return None,None
            sym,marg=detect(pos,pos+d); out.append(sym); mm=min(mm,marg); pos+=d
        return ''.join(out),mm
    best=None
    for parity in (0,1):
        for delta in DELTAS:
            for S in range(Sbase-25,Sbase+25):
                for t0 in range(SIV[0],SIV[1]+1):
                    if not syncpos(parity,delta,S,t0): continue
                    full,mm=runall(parity,delta,S,t0)
                    if not full: continue
                    msg=full[len(SYNC):len(SYNC)+NPAY]; crcd=full[len(SYNC)+NPAY:]
                    val=0
                    for ch in crcd: val=val*32+ALPHA.index(ch)
                    if (val&0xffffffff)==(zlib.crc32(msg.encode())&0xffffffff):
                        if best is None or mm>best[0]: best=(mm,msg)
    msg=best[1]
    pairs_s=','.join('%d/%d'%(cb[ch][0],cb[ch][1]) for ch in ALPHA)
    return msg+'|'+pairs_s

# ---------- Scarred Inscription (reconstruct original from 9 copies, 1 sub+1 indel) ----------
def solve_scarred_inscription(spec, members, raw_spec):
    j=json.loads(members['inscriptions.json']); ALPHA=j['alphabet']; OL=j['original_length']; recs=j['records']
    def ed_le2(a,b):
        la,lb=len(a),len(b)
        if abs(la-lb)>2: return 3
        prev=list(range(lb+1))
        for i in range(1,la+1):
            cur=[i]+[0]*lb; mn=cur[0]
            for k in range(1,lb+1):
                cur[k]=min(prev[k]+1,cur[k-1]+1,prev[k-1]+(a[i-1]!=b[k-1]))
                if cur[k]<mn: mn=cur[k]
            if mn>2: return 3
            prev=cur
        return prev[lb]
    def candidates(copy):
        L=len(copy); out=set()
        if L==OL-1:
            for p in range(L+1):
                for ch in ALPHA: out.add(copy[:p]+ch+copy[p:])
        elif L==OL+1:
            for p in range(L): out.add(copy[:p]+copy[p+1:])
        elif L==OL: out.add(copy)
        for s in list(out):
            for p in range(len(s)):
                for ch in ALPHA:
                    if ch!=s[p]: out.add(s[:p]+ch+s[p+1:])
        return out
    orig={}
    for rec in recs:
        crc=rec['crc32']; copies=rec['copies']; found=None
        for seed in sorted(copies,key=len):
            for cand in candidates(seed):
                if len(cand)==OL and zlib.crc32(cand.encode())&0xffffffff==crc \
                   and all(ed_le2(cand,c)<=2 for c in copies):
                    found=cand; break
            if found: break
        orig[rec['index']]=found
    return ''.join(orig[i] for i in sorted(orig))

# ---------- Sequence Alignment (Needleman-Wunsch, min cost then lex-min ops) ----------
def solve_sequence_alignment(spec, members, raw_spec):
    j=json.loads(members['alignment.json'])
    A=j['first']; B=j['second']; SUB=j['substitution']; DEL=j['deletion']; INS=j['insertion']
    n,m=len(A),len(B)
    g=[[0]*(m+1) for _ in range(n+1)]
    for i in range(n-1,-1,-1): g[i][m]=g[i+1][m]+DEL[A[i]]
    for jj in range(m-1,-1,-1): g[n][jj]=g[n][jj+1]+INS[B[jj]]
    for i in range(n-1,-1,-1):
        for jj in range(m-1,-1,-1):
            g[i][jj]=min(DEL[A[i]]+g[i+1][jj], INS[B[jj]]+g[i][jj+1], SUB[A[i]][B[jj]]+g[i+1][jj+1])
    cost=g[0][0]; i=jj=0; ops=[]
    while i<n or jj<m:
        cur=g[i][jj]
        if i<n and DEL[A[i]]+g[i+1][jj]==cur: ops.append('D'); i+=1
        elif jj<m and INS[B[jj]]+g[i][jj+1]==cur: ops.append('I'); jj+=1
        else: ops.append('M'); i+=1; jj+=1
    return '%d|%s'%(cost,''.join(ops))

# ---------- Fractional Press (arithmetic decoding, exact rational) ----------
def solve_fractional_press(spec, members, raw_spec):
    import bisect
    from fractions import Fraction
    j=json.loads(members['press.json']); ALPHA=j['alphabet']; W=j['weights']; L=j['length']
    T=int(j['tag_hex'],16); DP=j['denominator_power']
    tot=sum(W); cum=[0]
    for w in W: cum.append(cum[-1]+w)
    tag=Fraction(T,1<<DP); lo=Fraction(0); hi=Fraction(1); out=[]
    for _ in range(L):
        width=hi-lo; x=(tag-lo)*tot/width
        s=min(bisect.bisect_right(cum,x)-1,len(W)-1)
        out.append(ALPHA[s])
        hi=lo+width*Fraction(cum[s+1],tot); lo=lo+width*Fraction(cum[s],tot)
    return ''.join(out)

# ---------- Resonance Kernel (robust FIR recovery + rotation, invert to ASCII) ----------
def solve_resonance_kernel(spec, members, raw_spec):
    import random
    from fractions import Fraction
    cal=json.loads(members['impulse-calibration.json']); ring=json.loads(members['shuffled-ring.json'])
    trials=cal['trials']; CR=cal['coefficient_range']; BR=cal['bias_range']; FA=cal['faults']
    hist=ring['history_oldest_first']; samples=ring['samples']; CRC=ring['message_crc32']
    def solve9(rows,b):
        n=9; M=[[Fraction(x) for x in rows[i]]+[Fraction(b[i])] for i in range(n)]
        for col in range(n):
            piv=next((r for r in range(col,n) if M[r][col]!=0),None)
            if piv is None: return None
            M[col],M[piv]=M[piv],M[col]; d=M[col][col]; M[col]=[x/d for x in M[col]]
            for r in range(n):
                if r!=col and M[r][col]!=0:
                    f=M[r][col]; M[r]=[M[r][k]-f*M[col][k] for k in range(n+1)]
        return [M[i][n] for i in range(n)]
    def predict(c,bias,stim): return sum(c[k]*stim[k] for k in range(9))+bias
    random.seed(0); best=None; idx=list(range(len(trials)))
    for _ in range(3000):
        pk=random.sample(idx,9); rows=[]; b=[]
        for i in pk:
            stim,out=trials[i]; rows.append(stim[1:]+[1]); b.append(out-stim[0])
        sol=solve9(rows,b)
        if sol is None or any(x.denominator!=1 for x in sol): continue
        cc=[int(x) for x in sol]
        if not all(CR[0]<=v<=CR[1] for v in cc[:8]) or not(BR[0]<=cc[8]<=BR[1]): continue
        c=[1]+cc[:8]; bias=cc[8]
        inl=sum(1 for stim,out in trials if predict(c,bias,stim)==out)
        if best is None or inl>best[0]: best=(inl,c,bias)
        if inl==len(trials)-FA: break
    _,c,bias=best; N=len(samples)
    for r in range(N):
        y=samples[r:]+samples[:r]; x=list(hist); msg=[]; ok=True
        for t in range(N):
            xt=y[t]-bias-sum(c[k]*x[len(x)-k] for k in range(1,9))
            if not(0<=xt<=255): ok=False; break
            msg.append(xt); x.append(xt)
        if ok and zlib.crc32(bytes(msg))&0xffffffff==CRC:
            return bytes(msg).decode('latin1')+'|'+','.join(map(str,c))+','+str(bias)
    raise RuntimeError('resonance: no rotation matched')

# ---------- Packed Oracle (reversible VM: recover packing+semantics, reverse program) ----------
def solve_packed_oracle(spec, members, raw_spec):
    from itertools import permutations
    af=json.loads(members['assembler-fixtures.json']); fx=af['fixtures']; faults=af['faults']
    ct=json.loads(members['compound-traces.json']); traces=ct['traces']
    exported=bytes.fromhex(json.loads(members['terminal.json'])['exported'])
    prog=members['program.bin']
    # 1. recover field permutation + masks from fixtures (modal xor, robust to faults)
    from collections import Counter
    perm_src=[0,0,0]; mask=[0,0,0]
    for i in range(3):
        bestj,bestm,bestc=0,0,-1
        for j in range(3):
            c=Counter(bytes.fromhex(f['packed'])[i]^f['logical'][j] for f in fx)
            m,cnt=c.most_common(1)[0]
            if cnt>bestc: bestj,bestm,bestc=j,m,cnt
        perm_src[i]=bestj; mask[i]=bestm
    fieldpos={perm_src[i]:i for i in range(3)}  # field-> packed pos
    def unpack(b):
        out=[]
        for i in range(0,len(b),3):
            rec=b[i:i+3]
            op=rec[fieldpos[0]]^mask[fieldpos[0]]; a=rec[fieldpos[1]]^mask[fieldpos[1]]; bb=rec[fieldpos[2]]^mask[fieldpos[2]]
            out.append((op,a,bb))
        return out
    # 2. joint inference of opcode map + export permutation from traces
    opvals=sorted({ins[0] for t in traces for ins in unpack(bytes.fromhex(t['packed_stream']))})
    OPS=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
    def rol(x,n): n&=7; return ((x<<n)|(x>>(8-n)))&255
    def fwd(op,r,a,b):
        if op=='XOR': r[a]^=b
        elif op=='ADD': r[a]=(r[a]+b)&255
        elif op=='ROL': r[a]=rol(r[a],b%8)
        elif op=='SWAP': r[a],r[b&15]=r[b&15],r[a]
        elif op=='MIX': r[a]=(r[a]+r[b&15])&255
        elif op=='MUL': r[a]=(r[a]*(b|1))&255
        elif op=='XORMIX': r[a]^=r[b&15]
    pre=[(list(bytes.fromhex(t['before'])),unpack(bytes.fromhex(t['packed_stream'])),list(bytes.fromhex(t['exported_after']))) for t in traces]
    opmap=None; P=None
    for perm in permutations(OPS):
        om=dict(zip(opvals,perm)); states=[]
        for before,insl,exp in pre:
            r=before[:]
            for (op,a,b) in insl: fwd(om[op],r,a,b)
            states.append(r)
        candP=[]; good=True
        for i in range(16):
            cand=set(range(16))
            for s,(_,_,exp) in zip(states,pre):
                cand={j for j in cand if s[j]==exp[i]}
                if not cand: break
            if len(cand)!=1: good=False; break
            candP.append(next(iter(cand)))
        if good and len(set(candP))==16:
            opmap=om; P=candP; break
    # 3. reverse program.bin
    def ror(x,n): n&=7; return ((x>>n)|(x<<(8-n)))&255
    def inv(op,r,a,b):
        if op=='XOR': r[a]^=b
        elif op=='ADD': r[a]=(r[a]-b)&255
        elif op=='ROL': r[a]=ror(r[a],b%8)
        elif op=='SWAP': r[a],r[b&15]=r[b&15],r[a]
        elif op=='MIX': r[a]=(r[a]-r[b&15])&255
        elif op=='MUL': r[a]=(r[a]*pow(b|1,-1,256))&255
        elif op=='XORMIX': r[a]^=r[b&15]
    final=[0]*16
    for i in range(16): final[P[i]]=exported[i]
    r=final[:]
    for (op,a,b) in reversed(unpack(prog)): inv(opmap[op],r,a,b)
    init=bytes(r)
    return (init.hex()+'|'+','.join(map(str,perm_src))+'|'+','.join(map(str,mask))
            +'|'+','.join(map(str,P))+'|'+','.join('%d:%s'%(k,opmap[k]) for k in sorted(opmap)))

# ---------- Field of Mirrors (GF(p): recover prime, affine, two deg-8 polys) ----------
def solve_field_of_mirrors(spec, members, raw_spec):
    import random, itertools
    b=json.loads(members['bench.json']); m=json.loads(members['mirrors.json'])
    RT=b['register_tests']; RF=b['register_faults']; TC=b['tag_calibration']; TF=b['tag_faults']; PI=b['prime_interval']
    rows=m['rows']; deg=m['degree']; CP=m['corrupted_pairs']
    def isprime(n):
        if n<2: return False
        for d in range(2,int(n**0.5)+1):
            if n%d==0: return False
        return True
    # prime
    p=max((p0 for p0 in range(PI[0],PI[1]+1) if isprime(p0)),
          key=lambda p0: sum(1 for a,bb,c,r in RT if (a*bb+c)%p0==r%p0))
    inv=lambda a:pow(a,-1,p)
    # affine tag=gain*x+bias
    bestA=None
    for i,j in itertools.combinations(range(len(TC)),2):
        (x1,t1),(x2,t2)=TC[i],TC[j]; dx=(x1-x2)%p
        if dx==0: continue
        gain=((t1-t2)*inv(dx))%p
        if gain==0: continue
        bias=(t1-gain*x1)%p
        inl=sum(1 for x,t in TC if (gain*x+bias)%p==t%p)
        if bestA is None or inl>bestA[0]: bestA=(inl,gain,bias)
    _,gain,bias=bestA; ig=inv(gain)
    pts=[]
    for r in rows:
        x=((r['tag']-bias)*ig)%p; v0,v1=r['pair']; pts.append((x,(v0+v1)%p,(v0*v1)%p))
    def mullin(poly,root):
        res=[0]*(len(poly)+1)
        for k,v in enumerate(poly): res[k]=(res[k]-v*root)%p; res[k+1]=(res[k+1]+v)%p
        return res
    def lagrange(xs,ys):
        n=len(xs); coef=[0]*n
        for i in range(n):
            num=[1]; den=1
            for j in range(n):
                if j==i: continue
                num=mullin(num,xs[j]); den=den*((xs[i]-xs[j])%p)%p
            c=ys[i]*inv(den)%p
            for k in range(len(num)): coef[k]=(coef[k]+c*num[k])%p
        return coef
    def polyval(coef,x):
        r=0
        for c in reversed(coef): r=(r*x+c)%p
        return r
    def polymul(A,B):
        r=[0]*(len(A)+len(B)-1)
        for i,a in enumerate(A):
            for j,bb in enumerate(B): r[i+j]=(r[i+j]+a*bb)%p
        return r
    random.seed(0); bestS=None; idx=list(range(len(pts)))
    for _ in range(1500):
        pk=random.sample(idx,deg+1); xs=[pts[i][0] for i in pk]
        if len(set(xs))<deg+1: continue
        S=lagrange(xs,[pts[i][1] for i in pk])
        inl=[i for i in idx if polyval(S,pts[i][0])==pts[i][1]]
        if bestS is None or len(inl)>len(bestS[0]): bestS=(inl,S)
        if len(inl)==len(pts)-CP: break
    goodidx,S=bestS
    Pr=lagrange([pts[i][0] for i in goodidx[:2*deg+1]],[pts[i][2] for i in goodidx[:2*deg+1]])
    S2=polymul(S,S); Q=[0]*max(len(S2),len(Pr))
    for k in range(len(Q)): Q[k]=((S2[k] if k<len(S2) else 0)-4*(Pr[k] if k<len(Pr) else 0))%p
    while len(Q)>1 and Q[-1]==0: Q.pop()
    def modsqrt(a):
        a%=p
        if a==0: return 0
        r=pow(a,(p+1)//4,p); return r if r*r%p==a else None
    D=[0]*(deg+1); d8=modsqrt(Q[2*deg]); D[deg]=d8
    for k in range(1,deg+1):
        mexp=2*deg-k; s=0
        for i in range(deg-k+1,deg+1):
            j=mexp-i
            if deg-k+1<=j<=deg: s=(s+D[i]*D[j])%p
        D[deg-k]=(Q[mexp]-s)%p*inv(2*d8)%p
    i2=inv(2)
    f=[((S[i] if i<len(S) else 0)+D[i])*i2%p for i in range(deg+1)]
    g=[((S[i] if i<len(S) else 0)-D[i])*i2%p for i in range(deg+1)]
    lo,hi=(f,g) if f<g else (g,f)
    badpts=sorted(pts[i][0] for i in idx if i not in goodidx)
    return '%d,%d,%d|%s|%s|%s'%(p,gain,bias,','.join(map(str,lo)),','.join(map(str,hi)),','.join(map(str,badpts)))

# ---------- State Bus (FSM output->input inversion from state 0) ----------
def solve_state_bus(spec, members, raw_spec):
    j=json.loads(members['observations.json']); probes=j['probes']; target=j['target']; ASHA=j.get('answer_sha256')
    nxtT={}; byso={}
    for s,i,o,ns in probes: nxtT[(s,i)]=ns; byso[(s,o)]=i
    s=0; inp=[]
    for o in target:
        i=byso[(s,o)]; inp.append(i); s=nxtT[(s,i)]
    ans=''.join(map(str,inp))
    if ASHA: assert hashlib.sha256(ans.encode()).hexdigest()==ASHA
    return ans

# ---------- Rational Refraction (Berlekamp-Welch rational recovery, 12 errors) ----------
def solve_rational_refraction(spec, members, raw_spec):
    j=json.loads(members['fractional.json']); p=j['prime']; dn=j['numerator_degree']
    dd=j['denominator_degree']; e=j['faults']; rows=j['rows']
    inv=lambda a:pow(a,-1,p)
    dA=dn+e; dB=dd+e; nA=dA+1; nB=dB; U=nA+nB; mx=max(dA,dB)
    M=[]; rhs=[]
    for x,y in rows:
        xp=[pow(x,k,p) for k in range(mx+1)]
        M.append([xp[k] for k in range(nA)]+[(-y*xp[k])%p for k in range(dB)]); rhs.append((y*xp[dB])%p)
    def solve(M,rhs,U):
        A=[M[i][:]+[rhs[i]] for i in range(len(M))]; piv=0; where=[-1]*U
        for col in range(U):
            pr=next((r for r in range(piv,len(A)) if A[r][col]%p!=0),None)
            if pr is None: continue
            A[piv],A[pr]=A[pr],A[piv]; ivv=inv(A[piv][col]); A[piv]=[v*ivv%p for v in A[piv]]
            for r in range(len(A)):
                if r!=piv and A[r][col]%p!=0:
                    f=A[r][col]; A[r]=[(A[r][k]-f*A[piv][k])%p for k in range(U+1)]
            where[col]=piv; piv+=1
        return [A[where[c]][U] if where[c]!=-1 else 0 for c in range(U)]
    sol=solve(M,rhs,U)
    Acoef=[sol[k] for k in range(nA)]; Bcoef=[sol[nA+k] for k in range(nB)]+[1]
    def ptrim(c):
        c=[v%p for v in c]
        while len(c)>1 and c[-1]==0: c.pop()
        return c
    def pdivmod(A,B):
        A=ptrim(A); B=ptrim(B); q=[0]*max(len(A)-len(B)+1,1)
        while len(A)>=len(B) and not(len(A)==1 and A[0]==0):
            d=len(A)-len(B); c=A[-1]*inv(B[-1])%p; q[d]=c
            for i in range(len(B)): A[d+i]=(A[d+i]-c*B[i])%p
            A=ptrim(A)
        return ptrim(q),A
    def pgcd(A,B):
        A=ptrim(A);B=ptrim(B)
        while not(len(B)==1 and B[0]==0):
            _,r=pdivmod(A,B); A,B=B,ptrim(r)
        ic=inv(A[-1]); return [v*ic%p for v in A]
    E=pgcd(Acoef,Bcoef); N,_=pdivmod(Acoef,E); D,_=pdivmod(Bcoef,E)
    icd=inv(D[-1]); D=[v*icd%p for v in D]; N=[v*icd%p for v in N]
    def pval(c,x):
        r=0
        for a in reversed(c): r=(r*x+a)%p
        return r
    bad=sorted(x for x,y in rows if (y*pval(D,x))%p!=pval(N,x)%p)
    return '%s|%s|%s'%(','.join(str(v%p) for v in N),','.join(str(v%p) for v in D),','.join(map(str,bad)))

# ---------- Postfix Scriptorium (recover 6-op bijection, decode postfix exprs) ----------
def solve_postfix_scriptorium(spec, members, raw_spec):
    from itertools import permutations
    j=json.loads(members['experiments.json']); TAGS=j['operators']; FA=j['faults']
    cal=j['calibration']; prog=j['program']
    OPS=['ADD','SUB','MUL','XOR','ROL','MIX']
    def rol(a,b): b&=7; return ((a<<b)|(a>>(8-b)))&255
    def ap(op,a,b):
        if op=='ADD': return (a+b)&255
        if op=='SUB': return (a-b)&255
        if op=='MUL': return (a*b)&255
        if op=='XOR': return a^b
        if op=='ROL': return rol(a,b%8)
        return (3*a+5*b)&255
    def ev(expr,m):
        st=[]
        for t in expr:
            if isinstance(t,int): st.append(t)
            else: b=st.pop(); a=st.pop(); st.append(ap(m[t],a,b))
        return st[-1]
    best=None
    for perm in permutations(OPS):
        m=dict(zip(TAGS,perm))
        c=sum(1 for e in cal if ev(e['expression'],m)==e['result'])
        if best is None or c>best[0]: best=(c,m)
        if c==len(cal)-FA: break
    m=best[1]
    msg=bytes(ev(e,m)&255 for e in prog)
    return msg.decode('latin1')+'|'+','.join('%s:%s'%(t,m[t]) for t in sorted(TAGS))

# ---------- Coupled Placement (QAP, branch & bound) ----------
def solve_coupled_placement(spec, members, raw_spec):
    j=json.loads(members['placement.json']); D=j['distance']; PL=j['placement']; IN=j['interaction']; n=len(PL)
    allowed=[[s for s in range(n) if PL[i][s] is not None] for i in range(n)]
    order=sorted(range(n),key=lambda i:len(allowed[i]))
    dmin=min(D[a][b] for a in range(n) for b in range(n) if a!=b)
    placed=[-1]*n; usedarr=[False]*n; best=[None,float('inf')]
    def total(asg):
        c=sum(PL[i][asg[i]] for i in range(n))
        for i in range(n):
            for k in range(i+1,n): c+=IN[i][k]*D[asg[i]][asg[k]]
        return c
    # greedy seed
    used=set(); ga=[-1]*n
    for i in order:
        bc=None;bs=None
        for s in allowed[i]:
            if s in used: continue
            c=PL[i][s]+sum(IN[i][k]*D[s][ga[k]] for k in order if ga[k]!=-1)
            if bc is None or c<bc: bc=c;bs=s
        ga[i]=bs; used.add(bs)
    best[1]=total(ga); best[0]=ga[:]
    def lb(idx,curcost):
        add=0
        for u in order[idx:]:
            bu=None
            for s in allowed[u]:
                if usedarr[s]: continue
                v=PL[u][s]+sum(IN[u][p]*D[s][placed[p]] for p in range(n) if placed[p]!=-1)
                if bu is None or v<bu: bu=v
            if bu is None: return float('inf')
            add+=bu
        rem=order[idx:]; m=len(rem)
        add+=dmin*sum(IN[rem[a]][rem[b]] for a in range(m) for b in range(a+1,m))
        return curcost+add
    def dfs(idx,curcost):
        if curcost>=best[1] or lb(idx,curcost)>=best[1]: return
        if idx==n:
            best[1]=curcost; best[0]=placed[:]; return
        i=order[idx]; cand=[]
        for s in allowed[i]:
            if usedarr[s]: continue
            inc=PL[i][s]+sum(IN[i][p]*D[s][placed[p]] for p in range(n) if placed[p]!=-1)
            cand.append((inc,s))
        cand.sort()
        for inc,s in cand:
            placed[i]=s; usedarr[s]=True; dfs(idx+1,curcost+inc); placed[i]=-1; usedarr[s]=False
    dfs(0,0)
    return ','.join(map(str,best[0]))+'|'+str(best[1])

# ---------- Stripe Morgue (RS stripe recovery over GF(257), 2 errors/group) ----------
def solve_stripe_morgue(spec, members, raw_spec):
    import itertools
    from collections import defaultdict
    card=json.loads(members['rack-card.json']); P=card['field']; NCOL=card['value_columns']; K=card['degree']+1
    groups=defaultdict(list)
    for key,data in members.items():
        if not key.startswith('shards/'): continue
        tag=data[:10].decode('latin1')
        res=[int.from_bytes(data[11+2*i:13+2*i],'big') for i in range(NCOL)]
        groups[tag].append((data[10],res,key[7:-4]))
    inv=lambda a:pow(a,-1,P)
    def interp(xs,ys):
        n=len(xs); coef=[0]*n
        for i in range(n):
            num=[1];den=1
            for j in range(n):
                if j==i: continue
                num2=[0]*(len(num)+1)
                for k,v in enumerate(num): num2[k]=(num2[k]-v*xs[j])%P; num2[k+1]=(num2[k+1]+v)%P
                num=num2; den=den*((xs[i]-xs[j])%P)%P
            c=ys[i]*inv(den)%P
            for k in range(len(num)): coef[k]=(coef[k]+c*num[k])%P
        return coef
    def pval(c,x):
        r=0
        for a in reversed(c): r=(r*x+a)%P
        return r
    chunks={}; badids=[]
    for tag,lst in groups.items():
        found=None
        for ex in itertools.combinations(range(len(lst)),2):
            clean=[lst[i] for i in range(len(lst)) if i not in ex]; xs=[c for c,_,_ in clean]
            ok=True
            for col in range(NCOL):
                ys=[r[col] for _,r,_ in clean]; cf=interp(xs[:K],ys[:K])
                if any(pval(cf,xs[t])!=ys[t] for t in range(K,len(clean))): ok=False; break
            if ok: found=(ex,clean,xs); break
        ex,clean,xs=found
        badids+=[lst[i][2] for i in ex]
        cc=[interp(xs[:K],[r[col] for _,r,_ in clean][:K]) for col in range(NCOL)]
        block=bytes(cc[col][r] for r in range(K) for col in range(NCOL))
        idx=block[0]; ln=block[1]; chars=block[2:2+ln]
        crc=int.from_bytes(block[2+ln:6+ln],'big')
        assert zlib.crc32(block[0:2+ln])&0xffffffff==crc
        chunks[idx]=chars.decode('ascii')
    msg=''.join(chunks[i] for i in sorted(chunks))
    return msg+'|'+','.join(sorted(badids))

# ---------- Blackout Timetable (gate inference + constrained DAG routing) ----------
def solve_blackout_timetable(spec, members, raw_spec):
    import functools
    from collections import defaultdict
    net=json.loads(members['network.json']); ge=json.loads(members['gate-experiments.json'])
    PR=ge['period_range']; gates={}
    for g in ge['gates']:
        obs=g['observations']; best=None
        for p in range(PR[0],PR[1]+1):
            for a in range(p):
                for s in range(1,p):
                    mism=sum(1 for t,o in obs if ((t-a)%p<s)!=bool(o))
                    if best is None or mism<best[0]: best=(mism,p,a,s)
        gates[g['gate']]=(best[1],best[2],best[3])
    E=net['edges']; ENB=net['energy']; RKB=net['risk']; DL=net['deadline']
    PCOL=net['permit_color']; PDISC=net['permit_discount']; CFEE=net['change_fee']
    CP=net['checkpoints']; START=net['nodes'][0]; END=net['nodes'][-1]; idx=lambda n:int(n[1:])
    adj=defaultdict(list)
    for e in E: adj[e[1]].append(e)
    def legal_dep(g,t):
        p,a,s=gates[g]
        for dt in range(p):
            if (t+dt-a)%p<s: return t+dt
        return None
    INF=float('inf')
    @functools.lru_cache(None)
    def rb(n):
        if n==END: return (0,0,0,0)
        bd=be=br=bt=INF
        for e in adj[n]:
            d,en,rk,tl=rb(e[2]); bd=min(bd,e[4]+d); be=min(be,e[5]+en); br=min(br,e[6]+rk); bt=min(bt,e[3]+tl)
        return (bd,be,br,bt)
    @functools.lru_cache(None)
    def reach(n):
        r={n}
        for e in adj[n]: r|=reach(e[2])
        return frozenset(r)
    cpbit={CP[0]:1,CP[1]:2}
    labels=defaultdict(lambda:defaultdict(list))
    labels[START][(None,0,0,0)]=[(0,0,0,0,(START,),None)]
    def dom(A,B):
        if A[0]<=B[0] and A[1]<=B[1] and A[2]<=B[2] and A[3]<=B[3]:
            if A[0]==B[0] and A[1]==B[1] and A[2]==B[2] and A[3]==B[3]:
                return (A[4],A[5] or '')<=(B[4],B[5] or '')
            return True
        return False
    def add_label(node,sk,lab):
        lst=labels[node][sk]
        for ex in lst:
            if dom(ex,lab): return
        lst[:]=[ex for ex in lst if not dom(lab,ex)]; lst.append(lab)
    best=[INF,None,None,None]
    for node in sorted(net['nodes'],key=idx):
        rbt=rb(node)[3]
        for sk,lst in list(labels[node].items()):
            last_color,colors,cp,vouch=sk
            for lab in lst:
                cost,t,en,rk,seq,vedge=lab
                if node==END and cp==3 and colors==15 and vouch==2 and en<=ENB and rk<=RKB and t<=DL:
                    key=(cost,t,seq,vedge or '')
                    if best[1] is None or key<(best[0],best[1],best[2],best[3] or ''): best=[cost,t,seq,vedge]
                if best[1] is not None and cost+rbt-(PDISC if vouch<2 else 0)>best[0]: continue
                for e in adj[node]:
                    eid,o,d,toll,dur,een,erk,ecol,g=e
                    ne=en+een; nr=rk+erk; rbd=rb(d)
                    if ne+rbd[1]>ENB or nr+rbd[2]>RKB: continue
                    dep=legal_dep(g,t)
                    if dep is None: continue
                    arr=dep+dur
                    if arr+rbd[0]>DL: continue
                    rd=reach(d)
                    if END not in rd: continue
                    if not(cp&1) and CP[0] not in rd: continue
                    if not(cp&2) and CP[1] not in rd: continue
                    ncolors=colors|(1<<ecol); addfee=CFEE if (last_color is not None and ecol!=last_color) else 0
                    ncp=cp|cpbit.get(d,0); nseq=seq+(d,)
                    branches=[(cost+toll+addfee,vouch,vedge)]
                    if vouch==1 and ecol==PCOL: branches.append((cost+max(0,toll-PDISC)+addfee,2,eid))
                    for ncost,nv,nve in branches:
                        nv2=1 if (d==CP[0] and nv==0) else nv
                        add_label(d,(ecol,ncolors,ncp,nv2),(ncost,arr,ne,nr,nseq,nve))
    cost,t,seq,vedge=best
    gstr=';'.join('%s:%d,%d,%d'%(gg,gates[gg][0],gates[gg][1],gates[gg][2]) for gg in sorted(gates))
    return gstr+'|'+'>'.join(seq)+'|'+vedge+'|'+str(cost)+'|'+str(t)

# ---------- State Echo (Mealy FSM reconstruction from noisy traces) ----------
def solve_state_echo(spec, members, raw_spec):
    from collections import defaultdict,Counter
    j=json.loads(members['compound-traces.json']); S=j['states']; IN=j['input_symbols']; T=j['traces']
    rec=json.loads(members['recording.json'])
    out=defaultdict(dict)
    for t in T: out[t['start']][t['inputs'][0]]=t['outputs'][0]
    inv=defaultdict(lambda:defaultdict(set))
    for s in out:
        for i,o in out[s].items(): inv[i][o].add(s)
    def ident(i,o):
        c=inv[i].get(o); return next(iter(c)) if c and len(c)==1 else None
    votes=defaultdict(Counter)
    for t in T:
        st=t['start']; inp=t['inputs']; o=t['outputs']; n=len(inp)
        for k in range(n):
            sk=st if k==0 else ident(inp[k],o[k])
            skp=t['end'] if k==n-1 else ident(inp[k+1],o[k+1])
            if sk is not None and skp is not None: votes[(sk,inp[k])][skp]+=1
    nxt={(s,i):votes[(s,i)].most_common(1)[0][0] for s in S for i in IN}
    inv2={s2:{o:i for i,o in out[s2].items()} for s2 in out}
    s=rec['initial']; msg=[]
    for o in rec['encoded']:
        i=inv2[s][o]; msg.append(i); s=nxt[(s,i)]
    inpstr=''.join(msg)
    ser='\n'.join('%s,%s,%d,%s'%(s2,i,out[s2][i],nxt[(s2,i)]) for s2 in sorted(S) for i in IN)
    return inpstr+'|'+hashlib.sha256(ser.encode()).hexdigest()

# ---------- Violet Transit (same routing family, inline gates) ----------
def solve_violet_transit(spec, members, raw_spec):
    import functools
    from collections import defaultdict
    net=json.loads(members['network.json']); E=net['edges']
    ENB=net['energy']; RKB=net['risk']; DL=net['deadline']
    PCOL=net['permit_color']; PDISC=net['permit_discount']; CFEE=net['change_fee']
    CP=net['checkpoints']; START=net['nodes'][0]; END=net['nodes'][-1]; idx=lambda n:int(n[1:])
    adj=defaultdict(list)
    for e in E: adj[e[1]].append(e)
    def legal_dep(per,pha,sp,t):
        for dt in range(per):
            if (t+dt-pha)%per<sp: return t+dt
        return None
    INF=float('inf')
    @functools.lru_cache(None)
    def rb(n):
        if n==END: return (0,0,0,0)
        bd=be=br=bt=INF
        for e in adj[n]:
            d,en,rk,tl=rb(e[2]); bd=min(bd,e[4]+d); be=min(be,e[5]+en); br=min(br,e[6]+rk); bt=min(bt,e[3]+tl)
        return (bd,be,br,bt)
    @functools.lru_cache(None)
    def reach(n):
        r={n}
        for e in adj[n]: r|=reach(e[2])
        return frozenset(r)
    cpbit={CP[0]:1,CP[1]:2}
    labels=defaultdict(lambda:defaultdict(list))
    labels[START][(None,0,0,0)]=[(0,0,0,0,(START,),None)]
    def dom(A,B):
        if A[0]<=B[0] and A[1]<=B[1] and A[2]<=B[2] and A[3]<=B[3]:
            if A[0]==B[0] and A[1]==B[1] and A[2]==B[2] and A[3]==B[3]:
                return (A[4],A[5] or '')<=(B[4],B[5] or '')
            return True
        return False
    def add_label(node,sk,lab):
        lst=labels[node][sk]
        for ex in lst:
            if dom(ex,lab): return
        lst[:]=[ex for ex in lst if not dom(lab,ex)]; lst.append(lab)
    best=[INF,None,None,None]
    for node in sorted(net['nodes'],key=idx):
        rbt=rb(node)[3]
        for sk,lst in list(labels[node].items()):
            last_color,colors,cp,vouch=sk
            for lab in lst:
                cost,t,en,rk,seq,vedge=lab
                if node==END and cp==3 and colors==15 and vouch==2 and en<=ENB and rk<=RKB and t<=DL:
                    key=(cost,t,seq,vedge or '')
                    if best[1] is None or key<(best[0],best[1],best[2],best[3] or ''): best=[cost,t,seq,vedge]
                if best[1] is not None and cost+rbt-(PDISC if vouch<2 else 0)>best[0]: continue
                for e in adj[node]:
                    eid,o,d,toll,dur,een,erk,ecol,per,pha,sp=e
                    ne=en+een; nr=rk+erk; rbd=rb(d)
                    if ne+rbd[1]>ENB or nr+rbd[2]>RKB: continue
                    dep=legal_dep(per,pha,sp,t)
                    if dep is None: continue
                    arr=dep+dur
                    if arr+rbd[0]>DL: continue
                    rd=reach(d)
                    if END not in rd: continue
                    if not(cp&1) and CP[0] not in rd: continue
                    if not(cp&2) and CP[1] not in rd: continue
                    ncolors=colors|(1<<ecol); addfee=CFEE if (last_color is not None and ecol!=last_color) else 0
                    ncp=cp|cpbit.get(d,0); nseq=seq+(d,)
                    branches=[(cost+toll+addfee,vouch,vedge)]
                    if vouch==1 and ecol==PCOL: branches.append((cost+max(0,toll-PDISC)+addfee,2,eid))
                    for ncost,nv,nve in branches:
                        nv2=1 if (d==CP[0] and nv==0) else nv
                        add_label(d,(ecol,ncolors,ncp,nv2),(ncost,arr,ne,nr,nseq,nve))
    cost,t,seq,vedge=best
    return '>'.join(seq)+'|'+vedge+'|'+str(cost)+'|'+str(t)

REGISTRY={
 'Violet Transit: Curfew Network': solve_violet_transit,
 'State Echo': solve_state_echo,
 'Blackout Timetable': solve_blackout_timetable,
 'Stripe Morgue': solve_stripe_morgue,
 'Coupled Placement': solve_coupled_placement,
 'Postfix Scriptorium': solve_postfix_scriptorium,
 'Rational Refraction': solve_rational_refraction,
 'State Bus': solve_state_bus,
 'Field of Mirrors': solve_field_of_mirrors,
 'Packed Oracle': solve_packed_oracle,
 'Resonance Kernel': solve_resonance_kernel,
 'Fractional Press': solve_fractional_press,
 'Sequence Alignment': solve_sequence_alignment,
 'Scarred Inscription': solve_scarred_inscription,
 'Phantom Choir: Detuned Pilot': solve_phantom_choir,
 'Residue Mirror': solve_residue_mirror,
 'Phase Mesh': solve_phase_mesh,
 'Threefold Budget': solve_threefold_budget,
 'Meridian Ash: Broken Datum': solve_meridian_ash,
 'Overlapping Export': solve_overlapping_export,
 'Reversible Loom': solve_reversible_loom,
 'Adjacent Powers': solve_adjacent_powers,
 'Feedback Alphabet': solve_feedback_alphabet,
 'Frozen Recurrence': solve_frozen_recurrence,
 'Mutual Preference': solve_mutual_preference,
 'Spectrum Card': solve_spectrum_card,
 'Archive of Echoes: Broken Directory': solve_archive_echoes,
 'Fragmented Seating': solve_fragmented_seating,
}
