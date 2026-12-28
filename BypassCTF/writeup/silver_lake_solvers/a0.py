import json,hashlib,zlib,base64
L=open('archive.txt',encoding='utf-8').read().split('\n');H=json.loads(L[0])
R={int(l.split('|',1)[0]):base64.b85decode(l.split('|',1)[1]) for l in L[1:] if l}
def adec(n,prev):
    c=R[n];s=hashlib.shake_256(b'WS'+n.to_bytes(4,'big')+prev.encode()).digest(len(c))
    try:return zlib.decompress(bytes(a^b for a,b in zip(c,s))).decode()
    except zlib.error:return None
def go(n,ans):
    if isinstance(ans,list):ans='\n'.join(map(str,ans))
    p=adec(n,ans);print(n-1,'answers',repr(ans)[:700],'->','OK' if p else 'FAIL')
    if p:open(f'w{n}.json','w',encoding='utf-8').write(p);print(len(p),p[:6000])
    return p
if __name__=='__main__':
    h=dict(H);print({k:v for k,v in h.items() if k!='layers'},len(H['layers']),{k:len(v) for k,v in R.items()})
