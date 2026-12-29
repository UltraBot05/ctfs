import json,hashlib,zlib,struct,glob
c=json.load(open('p16/1_card.json'));cal=c['calibration']
(m,b),=[(m,b) for m in range(1,256,2) for b in range(256) if sum((m*i+b)%256!=o for i,o in cal)==c['faults']]
inv={(m*i+b)%256:i for i in range(256)};prev=c['initial_feedback'];out=bytearray()
for e in open('p16/1_capture.bin','rb').read(): out.append(inv[e]^prev);prev=e
print(m,b,hashlib.sha256(out).hexdigest()==c['archive_sha256'],bytes(out[256:304]));json.dump(out[256:304].decode(),open('a31.json','w'))
c=json.load(open('p16/2_card.json'));R={}
for f in glob.glob('p16/2_*.dat'):
    d=open(f,'rb').read()
    if len(d)<12: continue
    s,par,n,crc=struct.unpack('>HIHI',d[:12])
    if len(d)!=12+n: continue
    prev=0;k=(par^s*41)&255;p=bytearray()
    for x in d[12:]: prev=x^prev^k;p.append(prev)
    if zlib.crc32(p)==crc: R[s,par]=(crc,bytes(p))
par=0;out=b'';s=0 if (0,0) in R else 1
while (s,par) in R:
    par,p=R[s,par];out+=p;s+=1
out=out[:c['size']]
print(par==c['terminal_crc'],hashlib.sha256(out).hexdigest()==c['archive_sha256'],out[256:304]);json.dump(out[256:304].decode(),open('a32.json','w'))
