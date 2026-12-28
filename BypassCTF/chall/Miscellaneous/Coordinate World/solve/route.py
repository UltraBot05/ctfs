import hmac,hashlib
from PIL import Image
import numpy as np
def route(path):
    a=np.array(Image.open(path)).astype(int);K=b'845c755020ccf251'
    tag=((a[:,:,0]>>1)&15)*256+((a[:,:,1]>>1)&15)*16+((a[:,:,2]>>1)&15)
    h=lambda s:int(hmac.new(K,s.encode(),hashlib.sha256).hexdigest()[:3],16)
    g=lambda c,n:sorted((int(x),int(y)) for y,x in np.argwhere(a[:,:,c]&1) if tag[y,x]==h(f'{n}:{x}:{y}'))
    R,B=g(0,'R'),g(2,'B')
    assert len(R)==len(B)==50 and all(r[0]<b[0] for r,b in zip(R,B)) and all(b[0]<r[0] for b,r in zip(B,R[1:]))
    P={(r[0],b[1]) for r,b in zip(R,B)}
    c=min(P);out=[c];P.remove(c)
    while P:
        c=min(P,key=lambda p:(-((p[0]-c[0])**2+(p[1]-c[1])**2),p));out.append(c);P.remove(c)
    return out
