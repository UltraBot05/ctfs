exec(open('r.py').read())
n,R,J=cur()
cap,train=[o['json'] for o in R[0]['observations']]
par=lambda v:bin(v).count('1')&1
def enc(bits):
    h=0;out=[]
    for b in bits: x=h<<1|b; out.append(x); h=x&15
    return out
T=[(enc(map(int,t['input'])),list(map(int,t['output']))) for t in train['training']]
masks=[];pols=[]
for ch in range(3):
    sc=sorted((sum(par(x&m)^pol!=o[3*i+ch] for X,o in T for i,x in enumerate(X)),m,pol) for m in range(1,32) for pol in (0,1))
    print(sc[:2]); masks.append(sc[0][1]); pols.append(sc[0][2])
y=list(map(int,cap['encoded']));N=len(y)//3
cost={0:(0,[])}
for i in range(N):
    new={}
    for h,(c,path) in cost.items():
        for b in ((0,) if i>=N-4 else (0,1)):
            x=h<<1|b; d=c+sum(par(x&masks[k])^pols[k]!=y[3*i+k] for k in range(3))
            if x&15 not in new or d<new[x&15][0]: new[x&15]=(d,path+[b])
    cost=new
d,bits=cost[0]; bits=bits[:-4]
B=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,len(bits),8))
print(d,len(B),zlib.crc32(B[:-4])==int.from_bytes(B[-4:],'big'))
a1=B[:-4].decode()+'|'+','.join(map(str,masks))+'|'+''.join(map(str,pols))
o=R[1]['observations']; card=[x['json'] for x in o if 'json' in x][0]
F={}
for x in o:
    if 'base64' not in x: continue
    d=base64.b64decode(x['base64'])
    if len(d)<12: continue
    seq,prevc,ln,crc=struct.unpack('>HIHI',d[:12]); body=d[12:]
    if len(body)!=ln: continue
    last=0;pl=bytearray()
    for c in body:
        v=c^last^((prevc^seq*41)&255); pl.append(v); last=v
    if zlib.crc32(pl)==crc: F.setdefault((seq,prevc),set()).add((bytes(pl),crc))
def walk(seq,prev,acc):
    if len(acc)>=card['size']:
        if prev==card['terminal_crc'] and hashlib.sha256(acc).hexdigest()==card['archive_sha256']: yield acc
        return
    for s in (sorted({k[0] for k in F}) if seq is None else [seq]):
        for pl,crc in F.get((s,prev),()):
            yield from walk(s+1,crc,acc+pl)
s=next(walk(None,0,b'')); a2=s[256:304].decode()
save(a1,a2)
