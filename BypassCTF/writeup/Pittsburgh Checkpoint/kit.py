# solvers for puzzle types that repeat between challenges
import base64,collections,zlib,hashlib,random,itertools
from lib import *
def rational(j):
    p=j['prime'];R=j['rows'];n,d,e=j['numerator_degree'],j['denominator_degree'],j['faults']
    s,nl=solve_mod([[pow(x,k,p) for k in range(n+e+1)]+[-y*pow(x,k,p)%p for k in range(d+e)]+[y*pow(x,d+e,p)%p] for x,y in R],p)
    P,Q=s[:n+e+1],s[n+e+1:]+[1]; a,b=P,Q
    while a and not a[-1]: a=a[:-1]
    P=a
    while b: a,b=b,pdiv(a,b,p)[1]
    N=pdiv(P,a,p)[0];D=pdiv(Q,a,p)[0];iv=pow(D[-1],-1,p);N=[v*iv%p for v in N];D=[v*iv%p for v in D]
    ev=lambda c,x:sum(v*pow(x,k,p) for k,v in enumerate(c))%p
    bad=sorted(x for x,y in R if ev(N,x)!=y*ev(D,x)%p); print(nl,len(N),len(D),len(bad)); assert len(bad)==e
    return '|'.join(','.join(map(str,v)) for v in (N,D,bad))
def textile(r):
    card=obs(r,0);tab=[0]*95
    for q in obs(r,1)['witnesses']: tab[q['index']]=collections.Counter(q['observations']).most_common(1)[0][0]
    assert len(set(tab))==95; good={}
    for o in r['observations'][2:]:
        d=base64.b64decode(o['base64']);crc=int.from_bytes(d[:4],'big');n=int.from_bytes(d[4:6],'big');t=tab[:];out=[];q=d[7:]
        try:
            for i in range(0,len(q),2):
                assert q[i]
                for _ in range(q[i]): c=t.pop(q[i+1]);t.insert(0,c);out.append(c)
            assert len(out)==n
        except (AssertionError,IndexError): continue
        nx=sorted(range(n),key=lambda i:out[i])
        for s in range(n):
            i=s;m=[]
            for _ in range(n): i=nx[i];m.append(out[i])
            if zlib.crc32(bytes(m))==crc: good.setdefault(int(bytes(m[:2])),set()).add((bytes(m),crc,d[6]));break
    def rec(i,pv,ch):
        if i==card['parts']: yield ch;return
        for m,c,p in good.get(i,()):
            if pv is None or p==pv&255: yield from rec(i+1,c,ch+[m])
    for ch in rec(0,None,[]):
        v=b''.join(x[3:] for x in ch)
        if zlib.crc32(ch[-1])==card['terminal_crc32'] and card['archive_sha256'] in (hashlib.sha256(v).hexdigest(),hashlib.sha256(b''.join(ch)).hexdigest()): print('archive ok');return v.decode()
def sheared(r):
    cap=obs(r,0); K=obs(r,1)
    def ham(n):
        d=[n>>3&1,n>>2&1,n>>1&1,n&1];w=[0]*8;w[3],w[5],w[6],w[7]=d;w[1]=w[3]^w[5]^w[7];w[2]=w[3]^w[6]^w[7];w[4]=w[5]^w[6]^w[7];return w[1:]
    T=[(ham(n),o) for n,o in K['training']]
    mp=[min((sum(w[i]^z!=x[o] for w,x in T),i,z) for i in range(7) for z in (0,1))[1:] for o in range(7)]
    W=cap['word_count'];tg={t['tag']:t['actual_plane'] for t in K['plane_tags']};pl={tg[t]:cap['bits'][k*W:(k+1)*W] for k,t in enumerate(cap['planes'])};nb=[]
    for n in range(W):
        w=[0]*8
        for o,(i,z) in enumerate(mp): w[i+1]=int(pl[o][n])^z
        s=0
        for i in range(1,8): s^=i*w[i]
        if s: w[s]^=1
        nb.append(w[3]<<3|w[5]<<2|w[6]<<1|w[7])
    d=bytes(u<<4|v for u,v in zip(nb[::2],nb[1::2])); assert zlib.crc32(d[:-4])==int.from_bytes(d[-4:],'big')
    return d[:-4].decode()+'|'+','.join(str(i) for i,z in mp)+'|'+''.join(str(z) for i,z in mp)
NM=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
def ap(s,o,a,b,inv=0):
    if o=='XOR':s[a]^=b
    elif o=='ADD':s[a]=s[a]+(-b if inv else b)&255
    elif o=='ROL':k=(-b if inv else b)%8;s[a]=(s[a]<<k|s[a]>>(8-k))&255
    elif o=='SWAP':s[a],s[b]=s[b],s[a]
    elif o=='MIX':s[a]=s[a]+(-s[b] if inv else s[b])&255
    elif o=='MUL':s[a]=s[a]*(pow(b|1,-1,256) if inv else b|1)&255
    else:s[a]^=s[b]
def vm(TR,prog,term):
    # TR: (before, [(op,a,b)], exported). returns initial state, export map, opcode names
    N=len(term); ex=[max(range(N),key=lambda i:sum(u[i]==w[e] for u,_,w in TR)) for e in range(N)]; assert len(set(ex))==N,ex
    opc=sorted({q[0] for q in prog}|{q[0] for t in TR for q in t[1]}); assert len(opc)==7; res=[]
    for q in itertools.permutations(NM):
        m=dict(zip(opc,q));v=0
        for u,I,w in TR:
            s=list(u)
            try:
                for o,x,y in I: ap(s,m[o],x,y)
            except IndexError: v=9**9;break
            v+=sum(s[ex[e]]!=w[e] for e in range(N))
            if v>400: break
        res.append((v,q))
    res.sort();print('vm fit',res[:2]);m=dict(zip(opc,res[0][1]));s=[0]*N
    for e in range(N): s[ex[e]]=term[e]
    for o,x,y in reversed(prog): ap(s,m[o],x,y,1)
    return bytes(s),ex,m
def ghost(j):
    R=j['rows'];p=2**61-1;f=lambda x,u,v:[1]+x+[x[u]*x[v]]
    while 1:
        s8=random.sample(R,8)
        for u,v in itertools.combinations(range(6),2):
            c,nl=solve_mod([f(r['features'],u,v)+[r['output']%p] for r in s8],p)
            if nl!=0: continue
            c=[q-p if q>p//2 else q for q in c]
            if max(map(abs,c))>j['bound']: continue
            bad=[r['id'] for r in R if sum(q*w for q,w in zip(c,f(r['features'],u,v)))!=r['output']]
            if len(bad)<=j['corrupt_rows']: return f"{u},{v}|{','.join(map(str,c))}|{','.join(sorted(bad))}"
def spectrum(r):
    import io,wave,numpy as np
    O={o['name']:o for o in r['observations']};C=O['terminal-card.json']['json'];al=C['alphabet']
    def rd(k):
        w=wave.open(io.BytesIO(base64.b64decode(O[k]['base64'])));return np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float),w.getframerate()
    T,fs=rd('training.wav');X,_=rd('recording.wav');ts=C['training_symbols'];L=len(T)//len(ts);fac=L/C['nominal_training_samples'];F=np.array(C['nominal_frequency_candidates'])
    dem=lambda x:np.vstack([np.zeros(len(F)),np.cumsum(x[:,None]*np.exp(-2j*np.pi*np.outer(np.arange(len(x)),F/fac/fs)),0)])
    cs=dem(T);mp={}
    for i,c in enumerate(ts):
        e=abs(cs[(i+1)*L]-cs[i*L]);o=np.argsort(-e);mp[c]=tuple(sorted(o[:2].tolist()));assert e[o[1]]>1.5*e[o[2]]
    assert len(set(mp.values()))==32;cs=dem(X);ns=len(C['sync'])+C['payload_symbols']+7;pi=np.array([mp[c] for c in al]);best=[]
    for d in C['actual_duration_delta_candidates']:
        for u in ((L,L+d),(L+d,L),(L-d,L),(L,L-d),(L-d//2,L+d-d//2),(L+d-d//2,L-d//2)):
            ln=np.array([u[i%2] for i in range(ns)])
            for s in range(C['start_interval'][0],C['start_interval'][1]+1,3):
                p=s+np.r_[0,np.cumsum(ln)]
                if p[-1]>len(X): break
                E=abs(cs[p[1:]]-cs[p[:-1]])/ln[:,None];sc=E[:,pi[:,0]]+E[:,pi[:,1]];best.append((sc.max(1).mean(),s,u,''.join(al[i] for i in sc.argmax(1))))
    n=C['payload_symbols'];k=len(C['sync'])
    for q in sorted(best,reverse=True)[:50]:
        t=q[3];v=0
        for c in t[k+n:]: v=v*32+al.index(c)
        if t[:k]==C['sync'] and v==zlib.crc32(t[k:k+n].encode()):
            print('L',L,'fit',q[:3]);return t[k:k+n]+'|'+','.join(f'{F[mp[c][0]]}/{F[mp[c][1]]}' for c in al)
def recurrence(j):
    p=j['modulus'];T=j['traces'];K=j['order']
    def ev(c,s,n):
        h=list(s)
        for _ in range(n): h.append(sum(u*v for u,v in zip(c,reversed(h[-K:])))%p)
        return h[K:]
    while 1:
        q=random.sample(T,K);c,nl=solve_mod([t[K-1::-1]+[t[K]] for t in q],p)
        if c and nl==0 and all(sum(u!=v for u,v in zip(ev(c,t[:K],len(t)-K),t[K:]))<=1 for t in T): break
    J=lambda v:','.join(map(str,v));return J(c)+'|'+J(ev(c,j['terminal_seed'],j['forecast_count']))
def opfit(traces,step,names):
    # traces: (before,[ins],after); ins[0] is the opcode. brute force the opcode bijection
    opc=sorted({i[0] for t in traces for i in t[1]}); r=[]
    for q in itertools.permutations(names,len(opc)):
        m=dict(zip(opc,q));v=0
        for u,I,w in traces:
            s=list(u)
            for i in I: step(s,m[i[0]],i[1:],0)
            v+=s!=list(w)
        r.append((v,q))
    r.sort();print('opfit',opc,r[:2]);return dict(zip(opc,r[0][1]))
def unwind(prog,m,step,term):
    s=list(term)
    for i in reversed(prog): step(s,m[i[0]],i[1:],1)
    return s
def mealy(r):
    C=obs(r,0);R=obs(r,1);St=C['states'];I=C['input_symbols'];O={}
    for t in C['traces']: assert O.setdefault((t['start'],t['inputs'][0]),t['outputs'][0])==t['outputs'][0]
    sc=collections.defaultdict(collections.Counter)
    for t in C['traces']:
        for n in St: sc[t['start'],t['inputs'][0]][n]+=O[n,t['inputs'][1]]==t['outputs'][1]
    T={k:v.most_common(1)[0][0] for k,v in sc.items()};bad=0
    for t in C['traces']:
        s=t['start']
        for k,i in enumerate(t['inputs']):
            if O[s,i]!=t['outputs'][k]: bad+=k!=1
            s=T[s,i]
        bad+=s!=t['end']
    s=R['initial'];m=''
    for o in R['encoded']: i=next(i for i in I if O[s,i]==o);m+=i;s=T[s,i]
    print('hard violations',bad,s==R['terminal'],zlib.crc32(m.encode())==R['crc32'])
    return m+'|'+hashlib.sha256('\n'.join(f'{s},{i},{O[s,i]},{T[s,i]}' for s in St for i in I).encode()).hexdigest()
def trellis(r):
    E=obs(r,0);K=obs(r,1);par=lambda v:v.bit_count()&1;xs=[];ys=[]
    for t in K['training']:
        h=0
        for n,c in enumerate(t['input']): x=h<<1|int(c);h=x&15;xs.append(x);ys.append(t['output'][3*n:3*n+3])
    mk=[min((sum(par(x&q)^z!=int(y[c]) for x,y in zip(xs,ys)),q,z) for q in range(1,32) for z in (0,1))[1:] for c in range(3)]
    e=E['encoded'];st={0:(0,'')}
    for n in range(0,len(e),3):
        ns={}
        for h,(c,p) in st.items():
            for q in (0,1):
                x=h<<1|q;d=c+sum((par(x&m)^z)!=int(y) for (m,z),y in zip(mk,e[n:n+3]));k=x&15
                if k not in ns or d<ns[k][0]: ns[k]=(d,p+str(q))
        st=ns
    c,p=st[0];p=p[:-E['tail_bits']];d=int(p,2).to_bytes(len(p)//8,'big');print('errors',c,'crc',zlib.crc32(d[:-4])==int.from_bytes(d[-4:],'big'))
    return d[:-4].decode()+'|'+','.join(str(m) for m,z in mk)+'|'+''.join(str(z) for m,z in mk)
def circ(j):
    p=j['p'];n=len(j['target'][0]);best=(-1,);cv=lambda k,x:[sum(k[i]*x[(t-i)%n] for i in range(n))%p for t in range(n)]
    for x,y in j['probes']:
        k,nl=solve_mod([[x[(t-i)%n] for i in range(n)]+[y[t]] for t in range(n)],p)
        if nl==0: best=max(best,(sum(cv(k,u)==v for u,v in j['probes']),k))
    k=best[1];o=[]; print('kernel fits',best[0],'of',len(j['probes']))
    for y in j['target']: o+=solve_mod([[k[(t-i)%n] for i in range(n)]+[y[t]] for t in range(n)],p)[0]
    return bytes(o).rstrip(b'\0').decode()
def kernel(r):
    C=obs(r,0);cap=obs(r,1);p=2**61-1;T=C['trials'];K=C['kernel_length']
    while 1:
        s,nl=solve_mod([x+[1,y%p] for x,y in random.sample(T,K+1)],p)
        if nl!=0: continue
        s=[v-p if v>p//2 else v for v in s]
        if sum(sum(u*v for u,v in zip(s,x+[1]))!=y for x,y in T)<=C['faults']: break
    Y=cap['samples']
    for q in range(len(Y)):
        h=cap['history_oldest_first'][:]
        for y in Y[q:]+Y[:q]:
            v=y-s[K]-sum(s[k]*h[-k] for k in range(1,K))
            if not 0<=v<256: break
            h.append(v)
        else:
            m=bytes(h[K-1:])
            if zlib.crc32(m)==cap['message_crc32']: return m.decode()+'|'+','.join(map(str,s))
