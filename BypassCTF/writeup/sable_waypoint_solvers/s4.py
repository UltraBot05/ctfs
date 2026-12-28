from drv import *
import base64,io,wave,numpy as np
from scipy.optimize import milp,LinearConstraint,Bounds
a,b=load(4);C=a['terminal-card.json']
def wav(n):
    w=wave.open(io.BytesIO(base64.b64decode(a[n]['base64'])));print(w.getparams());return np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float)
tr,x=wav('training.wav'),wav('recording.wav')
F=np.array(C['nominal_frequency_candidates']);sr=8000
n=len(tr)//32;cf=n/C['nominal_training_samples'];print(n,cf)
def cum(x):
    t=np.arange(len(x));return np.vstack([np.zeros(len(F)),np.cumsum(x[:,None]*np.exp(-2j*np.pi*t[:,None]*F/cf/sr),0)])
ct=cum(tr);book={}
for i,s in enumerate(C['training_symbols']):
    e=abs(ct[(i+1)*n-20]-ct[i*n+20]);o=np.argsort(-e);book[s]=tuple(sorted(o[:2]));
    if e[o[1]]<1.6*e[o[2]]:print('weak',s,F[o[:4]],e[o[:4]])
print(len(set(book.values())))
cx=cum(x);best=[]
N=6+64+7
for d in C['actual_duration_delta_candidates']:
  for S in range(450,800):
    for first in (0,1):
      D=[S+(d if (i+first)%2 else 0) for i in range(N)];off=np.concatenate([[0],np.cumsum(D)])
      st=np.arange(0,601)
      st=st[st+off[-1]<=len(x)]
      if len(st)==0:continue
      sc=0
      for i,s in enumerate(C['sync']):
        e=abs(cx[st+off[i+1]]-cx[st+off[i]]);sc=sc+e[:,book[s][0]]+e[:,book[s][1]]
      j=sc.argmax();best.append((sc[j],d,S,first,st[j]))
best.sort(reverse=True);print(best[:6])
inv={v:k for k,v in book.items()};al=C['alphabet'];sols=set()
import zlib as Z
for sc,d,S,first,s0 in best[:4000]:
  for s0 in range(max(0,s0-8),s0+9,8):
    D=[S+(d if (i+first)%2 else 0) for i in range(N)];p=s0+np.concatenate([[0],np.cumsum(D)])
    if p[-1]>len(x):continue
    e=abs(cx[p[1:]]-cx[p[:-1]]);t=''
    for r in e:
        t+=max(book,key=lambda k:r[book[k][0]]+r[book[k][1]])
    m=t[6:70];v=0
    for q in t[70:]:v=v*32+al.index(q)
    if v==Z.crc32(m.encode()) :sols.add((m,d,S,first))
print(t,sols)
m=[*sols][0][0]
A1=m+'|'+','.join('%d/%d'%tuple(F[list(book[s])]) for s in al)
I=b['budgets.json']['items'];B=b['budgets.json']['budgets'];W=np.array([i['costs'] for i in I]).T;v=np.array([i['value'] for i in I])
def opt(fix):
    lb=np.zeros(len(I));ub=np.ones(len(I))
    for k,q in fix.items():lb[k]=ub[k]=q
    r=milp(-v,constraints=LinearConstraint(W,ub=B),integrality=np.ones(len(I)),bounds=Bounds(lb,ub));return round(-r.fun) if r.success else -1
o=opt({});fix={}
for k in range(len(I)):
    fix[k]=1
    if opt(fix)!=o:fix[k]=0
go(4,[A1,f"{o}|"+','.join(I[k]['id'] for k in fix if fix[k])])
