import struct, json, hashlib, itertools
raw=open('rec13.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
cc=recs[0]['observations'][0]['json']
probes=cc['probes']; target=cc['target']; LEN=cc['length']; TSHA=cc['answer_sha256']
B=7
blocks=[]
for pl,ci in probes:
    for k in range(0,len(pl),B):
        blocks.append((pl[k:k+B],ci[k:k+B]))
# find perm pi (cipher pos i <- plain pos pi[i]) and bijection S (plain->cipher)
found=None
for pi in itertools.permutations(range(B)):
    S={}; ok=True; inv={}
    for pl,ci in blocks:
        for i in range(B):
            a=pl[pi[i]]; b=ci[i]
            if a in S and S[a]!=b: ok=False;break
            if b in inv and inv[b]!=a: ok=False;break
            S[a]=b; inv[b]=a
        if not ok: break
    if ok: found=(pi,S,inv); break
assert found,'no perm/bijection'
pi,S,inv=found
# decrypt target: plain[pi[i]] = inv[ci[i]]
out=[]
for k in range(0,len(target),B):
    blk=target[k:k+B]; p=['']*B
    for i in range(B): p[pi[i]]=inv[blk[i]]
    out.append(''.join(p))
msg=''.join(out)[:LEN]
print('sha ok',hashlib.sha256(msg.encode()).hexdigest()==TSHA)
assert hashlib.sha256(msg.encode()).hexdigest()==TSHA
open('ans25.txt','w').write(msg); print('ANSWER',msg)
