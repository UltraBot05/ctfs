import json,hashlib,hmac,base64,zlib
d=json.load(open('../../chall/Miscellaneous/Silver Lake SUpply Run/Silver_Lake_Supply_Run.txt',encoding='utf8'))
a=d['sealed_archive'];D=a['descriptor']
tok='b89fee0bfd51fe1eb0df73eb2ec37871a3fdee450f746a3f677619a3ba21885a'
c=base64.b64decode(a['data']);k=hashlib.sha256(tok.encode()).digest();n=bytes.fromhex(D['nonce'])
s=b''.join(hmac.new(k,n+i.to_bytes(4,'big'),'sha256').digest() for i in range(len(c)//32+1))
p=zlib.decompress(bytes(x^y for x,y in zip(c,s)))
assert hashlib.sha256(p).hexdigest()==D['sha256'];open('archive.txt','wb').write(p);print('OK',len(p))
