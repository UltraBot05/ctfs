import re
def ptadd(P,Q,a,p):
    if P is None: return Q
    if Q is None: return P
    if P[0]==Q[0] and (P[1]+Q[1])%p==0: return None
    l=((3*P[0]*P[0]+a)*pow(2*P[1],-1,p) if P==Q else (Q[1]-P[1])*pow(Q[0]-P[0],-1,p))%p
    x=(l*l-P[0]-Q[0])%p; return (x,(l*(P[0]-x)-P[1])%p)
def ptmul(k,P,a,p):
    R=None
    while k:
        if k&1: R=ptadd(R,P,a,p)
        P=ptadd(P,P,a,p); k>>=1
    return R
