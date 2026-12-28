import struct,sys,collections
import numpy as np
from PIL import Image
p=sys.argv[1]
d=open(p,'rb').read();i=8;c=collections.Counter()
while i<len(d):
    n,t=struct.unpack('>I4s',d[i:i+8]);c[t]+=1
    if t==b'aSTr':print(struct.unpack('>I',d[i+8:i+12])[0],n,end='; ')
    elif t==b'tEXt':print(d[i+8:i+8+n])
    i+=12+n
print(c,len(d)-i)
im=np.array(Image.open(p).convert('RGB')).astype(int)
def cell(x,y,s):
    b=im[y:y+s,x:x+s].reshape(-1,3); return collections.Counter(map(tuple,b)).most_common(1)[0][0]
A=[[cell(35+10*c,90+10*r,10) for c in range(96)] for r in range(96)]
print(collections.Counter(sum(A,[])))
P=[(1020,112),(1308,112),(1596,112),(1020,438),(1308,438),(1596,438)]
pal=sorted(set(sum(A,[])));A=np.array([[pal.index(v) for v in r] for r in A])
for k,(x,y) in enumerate(P):
    q=[[collections.Counter(map(tuple,im[y+25*r:y+25*r+25,x+25*c:x+25*c+25].reshape(-1,3))) for c in range(11)] for r in range(11)]
    q=np.array([[pal.index(max((t for t in pal),key=lambda t:z[t])) for z in r] for r in q])
    res=[]
    for f in range(2):
        for rot in range(4):
            w=np.rot90(q[:,::-1] if f else q,rot)
            for r in range(86):
                for c in range(86):
                    m=(A[r:r+11,c:c+11]==w).sum()
                    if m>=70:res.append((int(m),f,rot,r,c))
    print('ABCDEF'[k],sorted(res,reverse=True)[:20])
