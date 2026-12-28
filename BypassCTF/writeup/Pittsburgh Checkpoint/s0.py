# python -I s0.py <file.cvm> <outdir> : rebuild the CVM9 opcodes, run every program, decrypt the archive
import sys,json,struct,hashlib,hmac,zlib,collections
d=open(sys.argv[1],'rb').read(); n=struct.unpack('<I',d[4:8])[0]; C=json.loads(d[8:8+n]); code=d[8+n:8+n+C['bytecode_length']]; ct=d[8+n+C['bytecode_length']:]
OPS=list(C['operations']); W=65535
def step(op,a,b,c,i,R,M,pc):
    R=R[:];M=M[:];x,y=R[b],R[c];np=pc+1
    if op=='MOV':R[a]=x
    elif op=='ADD':R[a]=x+y&W
    elif op=='SUB':R[a]=x-y&W
    elif op=='XOR':R[a]=x^y
    elif op=='AND':R[a]=x&y
    elif op=='OR':R[a]=x|y
    elif op=='ROL':s=(y+i)%16;R[a]=(x<<s|x>>(16-s))&W
    elif op=='MUL':R[a]=x*y&W
    elif op=='LOADI':R[a]=i
    elif op=='LOAD':R[a]=M[(x+i)%16]
    elif op=='STORE':M[(x+i)%16]=R[a]
    elif op=='SWAP':R[a],R[b]=R[b],R[a]
    elif op=='JNZ':np=i if R[a] else np
    elif op=='CMPLT':R[a]=int(x<y)
    elif op=='ADC':R[a]=x+y+(i&1)&W
    elif op=='NOT':R[a]=~x&W
    return [R,M,np]
term=[]
for m in C['modules']:
    fp=m['logical_register_fingerprints']; reg={p:fp.index(f) for p,f in m['physical_probe']}; assert len(reg)==8
    cand=collections.defaultdict(lambda:set(OPS))
    for t in m['calibrations']:
        o,a,b,c,i=t['word']; cand[o]={q for q in cand[o] if step(q,reg[a],reg[b],reg[c],i,*t['before'])==t['after']}
    while any(len(v)>1 for v in cand.values()):
        one={next(iter(v)) for v in cand.values() if len(v)==1}; nw={o:(v if len(v)==1 else v-one) for o,v in cand.items()}
        if nw==dict(cand): break
        cand=nw
    assert all(len(v)==1 for v in cand.values()),dict(cand)
    op={o:next(iter(v)) for o,v in cand.items()}; assert len(set(op.values()))==len(op)
    for p in m['programs']:
        s=[p['initial_registers'],p['initial_memory'],0]; k=0
        while s[2]<p['words']:
            o,a,b,c,i=struct.unpack_from('<BBBBH',code,p['offset']+6*s[2]); s=step(op[o],reg[a],reg[b],reg[c],i,*s); k+=1; assert k<10**7
        term.append(s); print(m['module'],len(op),'steps',k,'pc',s[2])
A=C['archive']; tok=hashlib.sha256(json.dumps(term,separators=(',',':')).encode()).hexdigest(); key=hashlib.sha256(tok.encode()).digest(); nn=bytes.fromhex(A['nonce'])
ks=b''.join(hmac.new(key,nn+struct.pack('>I',i),hashlib.sha256).digest() for i in range(len(ct)//32+1))
x=zlib.decompress(bytes(u^v for u,v in zip(ct,ks))); assert hashlib.sha256(x).hexdigest()==A['sha256'],'sha'
open(sys.argv[2]+'/inner.bin','wb').write(x); print('token',tok,'archive sha ok',len(x))
