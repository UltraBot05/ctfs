import json,hashlib,sys
D=json.load(open('ch.json'))
def dec(n,res):
    r=next(x for x in D['remaining_dockets'] if x['number']==n)
    k=hashlib.sha256(json.dumps(res,separators=(',',':')).encode()).digest()
    c=bytes.fromhex(r['ciphertext']);no=bytes.fromhex(r['nonce'])
    s=b''.join(hashlib.blake2s(no+i.to_bytes(4,'big'),key=k).digest() for i in range(len(c)//32+1))
    p=bytes(a^b for a,b in zip(c,s))
    return p.decode() if hashlib.sha256(p).hexdigest()==r['digest'] else None
def step(n,res):
    p=dec(n,res);print(n-1,res if len(str(res))<600 else '...',"->",'OK' if p else 'FAIL')
    if p: open(f'p{n}.json','w').write(p);print(p[:9000])
    return p
