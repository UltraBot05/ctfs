from drv import *
from functools import lru_cache
d=json.load(open('p38.json'))['data'];A,B,c=d['source'],d['target'],d['costs']
@lru_cache(None)
def f(i,j):
    if i==j==0:return 0
    o=[]
    if i:o.append(f(i-1,j)+c['delete'])
    if j:o.append(f(i,j-1)+c['insert'])
    if i and j:o.append(f(i-1,j-1)+(A[i-1]!=B[j-1])*c['replace'])
    if i>1 and j>1 and A[i-2:i]==B[j-2:j][::-1]:o.append(f(i-2,j-2)+c['swap'])
    return min(o)
step(39,f(len(A),len(B)))
