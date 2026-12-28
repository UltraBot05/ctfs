from drv import *
from fractions import Fraction as Fr
import zlib as Z
a,b=load(33);a=a['press.json'];b=b['observations.json']
w=a['weights'];T=sum(w);t=Fr(int(a['tag_hex'],16),1<<a['denominator_power']);m=''
for _ in range(a['length']):
    t*=T;c=0
    for ch,q in zip(a['alphabet'],w):
        if t<c+q:t=(t-c)/q;m+=ch;break
        c+=q
print(m,Z.crc32(m.encode())==a['crc32'])
B=b['base'];H,W=len(B),len(B[0]);O=b['observations'];D=[(0,-1),(1,0),(0,1),(-1,0)];A2=None
for rot in range(4):
    for rf in (1,-1):
        for x0 in range(W):
            for y0 in range(H):
                x,y=x0,y0;e=B[y][x]!=O[0]
                for mv,o in zip(b['moves'],O[1:]):
                    d=D[(rot+rf*mv)%4];x+=d[0];y+=d[1]
                    if not(0<=x<W and 0<=y<H):break
                    e+=B[y][x]!=o
                    if e>7:break
                else:
                    s=f'{x0},{y0}|{x},{y}';k=[q for q in (s,f'{y0},{x0}|{y},{x}') if hashlib.sha256(q.encode()).hexdigest()==b['answer_sha256']];print(s,e,k);A2=k[0] if k else A2
go(33,[m,A2])
