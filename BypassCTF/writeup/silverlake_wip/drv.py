import json,hashlib,base64,zlib,os
L=open('archive.txt',encoding='utf8').read().split('\n')
H=json.loads(L[0]);R={int(l.split('|',1)[0]):l.split('|',1)[1] for l in L[1:] if l}
def dispatch():
    G=H.get('glyphs')
    st={0:(0,0,(0,))}
    S={(0,0):(0,(0,))}
    for lay in H['layers']:
        T={}
        for (n,c),(r,p) in S.items():
            for a,b,co,rw in lay:
                if a==n and c+co<=H['budget']:
                    k=(b,c+co);v=(r+rw,p+(b,))
                    if k not in T or v[0]>T[k][0] or (v[0]==T[k][0] and v[1]<T[k][1]):T[k]=v
        S=T
    return min(S.values(),key=lambda v:(-v[0],v[1]))
def dec(n,prev):
    c=base64.b85decode(R[n])
    s=hashlib.shake_256(b'WS'+n.to_bytes(4,'big')+prev.encode()).digest(len(c))
    try:return zlib.decompress(bytes(a^b for a,b in zip(c,s)))
    except zlib.error:return None
def go(n,ans):
    """ans = canonical answers of batch n, opens batch n+1"""
    A=json.load(open('answers.json')) if os.path.exists('answers.json') else {}
    p=dec(n+1,'\n'.join(ans)) if n else dec(1,ans[0])
    if p is None:print('REJECTED',n);return False
    A[str(n)]=ans;json.dump(A,open('answers.json','w'),indent=1)
    open(f'b{n+1}.json','wb').write(p);print('OPENED',n+1,len(p));show(n+1);return True
def show(n,lim=2500):
    t=open(f'b{n}.json',encoding='utf8').read()
    try:d=json.loads(t)
    except Exception:print(t[:500]);return
    print({k:v for k,v in d.items() if k!='cases'})
    for i,c in enumerate(d['cases']):
        print('--- case',i,len(json.dumps(c)))
        for k,v in c.items():
            s=json.dumps(v,ensure_ascii=False);print(' ',k,':',s[:lim],('...%d'%len(s) if len(s)>lim else ''))
