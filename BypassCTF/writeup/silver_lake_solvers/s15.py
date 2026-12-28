from drv import *
from functools import lru_cache
import sys;sys.setrecursionlimit(9999)
d=json.load(open('p15.json'))['data'];A,B,M=d['A'],d['B'],d['matrix']
INF=(10**9,())
@lru_cache(None)
def f(k,i,j): # best with first indices >=i,>=j
    if k==0:return(0,())
    if i>=len(A) or j>=len(B):return INF
    v,o=f(k-1,i+2,j+2)
    return min((v-M[A[i]][B[j]],((i,j),)+o),f(k,i+1,j),f(k,i,j+1))
v,o=f(9,0,0)
step(16,[-v,[list(x) for x in o]])
