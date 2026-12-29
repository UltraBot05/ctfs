import pickle,hashlib,zlib,struct,json,sys,itertools
disp,recs=pickle.load(open('recs.pkl','rb'))
def open_rec(n,prev):
    for c in itertools.product(*recs[n]):
        c=b''.join(c)
        x=hashlib.shake_256(b'SR'+struct.pack('>I',n)+prev.encode()).digest(len(c))
        try: return zlib.decompress(bytes(a^b for a,b in zip(c,x)))
        except zlib.error: pass
def parse(t):
    assert t[:4]==b'LNP3'; o=4; out=[]
    while o<len(t):
        n=struct.unpack('<I',t[o:o+4])[0]; out.append(json.loads(t[o+4:o+4+n])); o+=4+n
    return out
def show(o,d=0):
    if isinstance(o,dict): return {k:show(v) for k,v in o.items()}
    if isinstance(o,list): 
        r=[show(v) for v in o[:4]]
        return r+['...(%d)'%len(o)] if len(o)>4 else r
    if isinstance(o,str) and len(o)>200: return o[:100]+'...(%d chars)'%len(o)
    return o
def dump(R):
    for x in R:
        print('=====',x['record']); print(x['specification'])
        for o in x['observations'][:7]:
            print('--',o['name'],{k:show(v) for k,v in o.items() if k!='name'} .__repr__()[:900])
def chain(sols):
    prev=disp
    for i,a in enumerate(sols,1): prev='\n'.join(a)
    return prev
import os,collections,re,base64
ANS=json.load(open('ans.json')) if os.path.exists('ans.json') else []
def cur():
    n=len(ANS)+1
    R=parse(open_rec(n,disp if not ANS else '\n'.join(ANS[-1])))
    return n,R,[x['observations'][0].get('json') for x in R]
def save(a1,a2):
    n=len(ANS)+1; prev='\n'.join([a1,a2])
    ok=open_rec(n+1,prev)
    print(n,'A1=',a1[:200],'\nA2=',a2[:200],'\n NEXT OPENS' if ok else '\n FAIL')
    if ok: ANS.append([a1,a2]); json.dump(ANS,open('ans.json','w'))
def solve_lin(M,p):
    M=[r[:] for r in M]; rows=len(M); cols=len(M[0])-1; r=0; piv=[]
    for c in range(cols):
        q=next((i for i in range(r,rows) if M[i][c]%p),None)
        if q is None: continue
        M[r],M[q]=M[q],M[r]; iv=pow(M[r][c],-1,p); M[r]=[v*iv%p for v in M[r]]
        for i in range(rows):
            if i!=r and M[i][c]: f=M[i][c]; M[i]=[(a-f*b)%p for a,b in zip(M[i],M[r])]
        piv.append(c); r+=1
    if any(M[i][-1]%p for i in range(r,rows)): return None
    x=[0]*cols
    for i,c in enumerate(piv): x[c]=M[i][-1]
    return x
def bw(pts,k,e,p):
    # Q(x)=P(x)E(x), E monic deg e
    M=[]
    for x,y in pts:
        row=[pow(x,j,p) for j in range(k+e)]+[-y*pow(x,j,p)%p for j in range(e)]+[y*pow(x,e,p)%p]
        M.append(row)
    s=solve_lin(M,p)
    if s is None: return None
    Q=s[:k+e]; E=s[k+e:]+[1]; P=[0]*k
    for i in range(k-1,-1,-1):
        P[i]=Q[i+e]
        for j in range(e+1): Q[i+j]=(Q[i+j]-P[i]*E[j])%p
    return None if any(Q) else P
import numpy as np,io,wave
def wav(b64):
    w=wave.open(io.BytesIO(base64.b64decode(b64)))
    assert w.getsampwidth()==2
    a=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float).reshape(-1,w.getnchannels())
    return w.getframerate(),a
def power(seg,f,sr):
    return abs(np.dot(seg,np.exp(-2j*np.pi*f*np.arange(len(seg))/sr)))**2/max(len(seg),1)
def bursts(x,win=20,th=0.1):
    e=np.convolve(np.abs(x),np.ones(win)/win,'same'); on=e>th*e.max()
    d=np.diff(np.r_[0,on.astype(int),0]); return list(zip(np.where(d==1)[0],np.where(d==-1)[0]))
B32='0123456789ABCDEFGHIJKLMNOPQRSTUV'
