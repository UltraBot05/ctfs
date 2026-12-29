exec(open('r.py').read())
n,R,J=cur()
o=J[0]; d=base64.b64decode(o['image']); L={}
for m in re.finditer(b'(?=\x9d\x53\x52)',d):
    q=m.start()+3
    if q+23>len(d): continue
    ln=d[q+22]; e=q+23+ln
    blk=d[q:e+20]
    if len(blk)!=23+ln+20: continue
    body=blk[:23+ln]; dig=blk[23+ln:39+ln]
    if hashlib.sha256(body).digest()[:16]==dig and zlib.crc32(blk[:-4])==int.from_bytes(blk[-4:],'big'):
        L[dig]=(int.from_bytes(body[:2],'big'),body[6:22],body[23:])
h=bytes.fromhex(o['terminal']);ch=[]
while h!=bytes(16): s,par,pl=L[h];ch.append(pl);h=par
out=b''.join(ch[::-1]); print(len(ch),hashlib.sha256(out).hexdigest()==o['answer_sha256']); a1=out.decode()
x={y['name']:y for y in R[1]['observations']}; k=x['card.json']['json']; c=base64.b64decode(x['capture.bin']['base64'])
_,a,b=max((sum((a*i+b)&255==o_ for i,o_ in k['calibration']),a,b) for a in range(1,256,2) for b in range(256))
inv=pow(a,-1,256); prev=k['initial_feedback'];out=bytearray()
for v in c: out.append((((v-b)*inv)&255)^prev); prev=v
out=bytes(out[:k['size']]); print(hashlib.sha256(out).hexdigest()==k['archive_sha256'])
save(a1,out[256:304].decode())
