import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
a,b=load(8); j=obs(a)
pk=[]
for s in range(4):
    (n,f,m)=max((c[1],f,c[0]) for f in range(4) for c in collections.Counter(y[s]^x[f] for x,y in j['assembly']).most_common(1)); pk.append((f,m)); print(s,f,m,n,end='; ')
def un(y):
    r=[0]*4
    for s,(f,m) in enumerate(pk): r[f]=y[s]^m
    return r
def st(s,o,x,inv):
    a,b,c=x
    if o=='X': s[a]^=s[b]^s[c]
    elif o=='D': d=s[b]-s[c]; s[a]=(s[a]-d if inv else s[a]+d)&255
    elif o=='R': k=s[b]&7; k=-k%8 if inv else k; s[a]=(s[a]<<k|s[a]>>(8-k))&255
    else: s[a],s[b]=s[b],s[a]
T=[(u,[un(i) for i in I],w) for u,I,w in j['traces']]; m=opfit(T,st,'XDRS')
A1=bytes(unwind([un(i) for i in j['program']],m,st,j['terminal'])).hex()
j=obs(b); W=65535
def st2(s,o,x,inv):
    a,b=x
    if o=='XOR':s[a]^=b
    elif o=='ADD':s[a]=s[a]+(-b if inv else b)&W
    elif o=='ROT':k=(-b if inv else b)%16;s[a]=(s[a]<<k|s[a]>>(16-k))&W
    elif o=='SWAP':s[a],s[b]=s[b],s[a]
    elif o=='MIX':s[a]=s[a]+(-s[b] if inv else s[b])&W
    elif o=='MUL':s[a]=s[a]*(pow(2*b+1,-1,65536) if inv else 2*b+1)&W
    else:s[a]^=s[b]&0xfff0
m=opfit(j['probes'],st2,['XOR','ADD','ROT','SWAP','MIX','MUL','ANDXOR'])
finish(8,[A1,','.join(map(str,unwind(j['program'],m,st2,j['terminal'])))])
