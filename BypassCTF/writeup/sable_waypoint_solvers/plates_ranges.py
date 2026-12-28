import sys,collections,itertools
import numpy as np
from PIL import Image
im=np.array(Image.open(sys.argv[1]).convert('L')).astype(int)
C=[[(72,58),(44,72),(44,2)],[(58,58),(44,30),(16,16)],[(72,72),(30,16),(2,58)],[(72,30),(58,2),(30,2)],[(72,2),(16,30),(2,16)],[(16,72),(16,2),(2,44)]]
R=[[0,5,5233],[2,4,1764],[1,5,980],[1,4,196],[3,4,3332],[0,4,6664],[1,3,1960],[2,5,196],[0,1,4900],[1,2,1960],[4,5,784],[2,3,6272],[3,5,4900],[0,2,4900],[0,3,3332]]
for v in itertools.product(*C):
    s=sum((v[a][0]-v[b][0])**2+(v[a][1]-v[b][1])**2==d for a,b,d in R)
    if s>=9:print(s,v)
g=collections.Counter()
for r in range(96):
    for c in range(96):
        b=im[90+10*r:100+10*r,35+10*c:45+10*c]<100
        g[tuple(map(tuple,b))]+=1
print(len(g))
gl=list(g)
for k in range(0,len(gl),11):
    print(' '.join(f'{j:<10}' for j in range(k,min(k+11,len(gl)))))
    for y in range(10):print(' '.join(''.join('#' if q else '.' for q in gl[j][y]) for j in range(k,min(k+11,len(gl)))))
x,y=1020,112
print('\n'.join(''.join('#' if q<100 else ('.' if q<250 else ' ') for q in row) for row in im[y:y+25,x+100:x+125]))
