from drv import *
import hmac,base64,zlib
E=json.load(open('p43.json'))['data']['edges'];R=[]
def go(p,c):
    if p[-1]==12:R.append([c,p]);return
    for a,b,w in E:
        if a==p[-1] and b not in p:go(p+[b],c+w)
go([0],0);R.sort();R=R[:5]
for r in (R,[x[1] for x in R]):
    t=step(44,r)
    if t:break
x=D['sealed_archive'];z=x['descriptor'];c=base64.b64decode(x['data']);k=hashlib.sha256(t.encode()).digest();no=bytes.fromhex(z['nonce'])
s=b''.join(hmac.digest(k,no+i.to_bytes(4,'big'),'sha256') for i in range(len(c)//32+1))
o=zlib.decompress(bytes(a^b for a,b in zip(c,s)))
print(len(o),z['bytes'],hashlib.sha256(o).hexdigest()==z['sha256'])
open('archive.txt','wb').write(o);print(o[:3000]);print(o[-600:])
