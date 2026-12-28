from drv import *
import collections
a,b=load(31);a=a['job-shop.json'];J=a['jobs'];M=a['machines'];n=len(J)
def solve(T):
    bad=set()
    def rec(k,jr,mr,s):
        if len(s)==sum(map(len,J)):return s
        for j in range(n):
            if jr[j]+sum(d for _,d in J[j][k[j]:])>T:return
        for m in range(M):
            rem=[d for j in range(n) for q,d in J[j][k[j]:] if q==m]
            if mr[m]+sum(rem)>T:return
        key=(k,jr,mr)
        if key in bad:return
        for j in range(n):
            if k[j]<len(J[j]):
                m,d=J[j][k[j]];e=max(jr[j],mr[m])+d
                r=rec(k[:j]+(k[j]+1,)+k[j+1:],jr[:j]+(e,)+jr[j+1:],mr[:m]+(e,)+mr[m+1:],s+(j,))
                if r:return r
        bad.add(key)
    return rec((0,)*n,(0,)*n,(0,)*M,())
T=max(max(sum(d for _,d in j) for j in J),max(sum(d for j in J for q,d in j if q==m) for m in range(M)))
while not(r:=solve(T)):T+=1
A1=f'{T}|'+','.join(map(str,r));print(A1)
H=b['headers.json'];off={}
for m in('amber','obsidian'):off[m]=collections.Counter(c['raw']-c['trusted'] for c in H['clock_calibration'] if c['medium']==m).most_common(1)[0][0]
F={m:[(f['raw_time']-off[m],f['fragment']) for f in b[m+'.json']['fragments']] for m in off};print(off)
D=collections.defaultdict(list)
for h in H['headers']:D[h['digest']].append(h)
def pay(h):
    P=[[f for t,f in F[m] if abs(t-h['time'])<=2] for m in('amber','obsidian')]
    return {x+y for x in P[0] for y in P[1] if hashlib.sha256(f"{h['id']}|{h['sequence']}|{h['time']}|{x+y}|{h['parent']}".encode()).hexdigest()==h['digest']}
d=H['terminal'];ch=[];s=H['records']-1
while s>=0:
    c=[(h,p) for h in D[d] if h['sequence']==s for p in pay(h)];assert len({(h['id'],p) for h,p in c})==1,(s,c)
    ch.append((c[0][0]['id'],c[0][1]));d=c[0][0]['parent'];s-=1
assert d==H['genesis'];ch=ch[::-1]
go(31,[A1,','.join(i for i,_ in ch)+'|'+hashlib.sha256(''.join(p for _,p in ch).encode()).hexdigest()])
