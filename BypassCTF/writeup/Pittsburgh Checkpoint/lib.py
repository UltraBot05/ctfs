import sys,os,json,hashlib
sys.stdout.reconfigure(encoding="utf-8")
S=os.path.dirname(os.path.abspath(__file__)).replace('\\','/')
sys.path.insert(0,S)
from chain import dec
def load(i):
    b=open(f'{S}/out/s{i}.bin','rb').read(); p=4; r=[]
    while p<len(b):
        n=int.from_bytes(b[p+4:p+8],'big'); v=b[p+8:p+8+n].decode(); p+=8+n
        if b[p-8-n:p-4-n]==b'SPEC': h,_,t=v.partition('\n'); r.append({'record':h,'specification':t,'observations':[]})
        else: r[-1]['observations']=json.loads(v)
    return r
def obs(r,k=0): return r['observations'][k]['json']
def finish(i,ans):
    for a,r in zip(ans,load(i)):
        for o in r['observations']:
            h=isinstance(o.get('json'),dict) and o['json'].get('answer_sha256')
            if h: print(r['record'],'sha',hashlib.sha256(a.encode()).hexdigest()==h)
    prev='\n'.join(ans).encode(); print(ans if len(prev)<3000 else prev[:500]); b=dec(i+1,prev)
    open(f'{S}/out/s{i+1}.bin','wb').write(b); open(f'{S}/out/ans{i}.txt','wb').write(prev); show(i+1)
def solve_mod(M,p):
    # M augmented; returns one solution, nullity
    M=[r[:] for r in M]; n=len(M[0])-1; r=0; piv=[]
    for c in range(n):
        q=next((i for i in range(r,len(M)) if M[i][c]%p),None)
        if q is None: continue
        M[r],M[q]=M[q],M[r]; v=pow(M[r][c],-1,p); M[r]=[a*v%p for a in M[r]]
        for i in range(len(M)):
            if i!=r and M[i][c]:
                k=M[i][c]; M[i]=[(a-k*b)%p for a,b in zip(M[i],M[r])]
        piv.append(c); r+=1
    if any(M[i][n]%p for i in range(r,len(M))): return None,None
    x=[0]*n
    for i,c in enumerate(piv): x[c]=M[i][n]
    return x,n-r
def summ(v,d=0):
    if isinstance(v,dict):
        it=list(v.items()); s=', '.join(f'{k}: {summ(x,d+1)}' for k,x in it[:40]); return '{'+s+(f' ...({len(it)} keys)' if len(it)>40 else '')+'}'
    if isinstance(v,list):
        t=json.dumps(v)
        if len(t)<=700: return t
        k=6 if v and isinstance(v[0],(dict,list)) else 40
        return f'[len {len(v)}: '+', '.join(summ(x,d+1) for x in v[:k])+' ...]'
    t=json.dumps(v); return t if len(t)<1500 else f'<str len {len(v)}> '+t[:400]+'...'
def show(i):
    b=open(f'{S}/out/s{i}.bin','rb').read(); print('=== STAGE',i,len(b))
    if b[:4]!=b'CVM4': print(b[:500]); return
    for r in load(i):
        print('##',r['record'],'\n'+r['specification'])
        for o in r['observations'][:8]: print('  -',summ(o))
        if len(r['observations'])>8: print('  ... total',len(r['observations']))
def pdiv(a,b,p):
    a=a[:];q=[0]*(len(a)-len(b)+1);iv=pow(b[-1],-1,p)
    for i in range(len(q)-1,-1,-1):
        q[i]=a[i+len(b)-1]*iv%p
        for k,v in enumerate(b): a[i+k]=(a[i+k]-q[i]*v)%p
    while a and not a[-1]: a.pop()
    return q,a
def bw(pts,deg,e,p):
    s,nl=solve_mod([[pow(x,k,p) for k in range(deg+e+1)]+[-y*pow(x,k,p)%p for k in range(e)]+[y*pow(x,e,p)%p] for x,y in pts],p)
    q,r=pdiv(s[:deg+e+1],s[deg+e+1:]+[1],p); assert not r
    ev=lambda x:sum(v*pow(x,k,p) for k,v in enumerate(q))%p
    return q,[x for x,y in pts if ev(x)!=y]
