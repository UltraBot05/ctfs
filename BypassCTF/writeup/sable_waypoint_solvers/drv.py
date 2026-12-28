import json,hashlib,zlib,struct,os,re,html
import sys;sys.stdout.reconfigure(encoding="utf8")
B=os.path.dirname(os.path.abspath(__file__))+'/'
def recs():
    d=open(B+'s.png','rb').read();i=8;R={}
    while i<len(d):
        n,t=struct.unpack('>I4s',d[i:i+8])
        if t==b'aSTr':R[struct.unpack('>I',d[i+8:i+12])[0]]=d[i+12:i+8+n]
        i+=12+n
    return R
def dec(n,prev):
    c=recs()[n];k=hashlib.shake_256(b'SW'+struct.pack('>I',n)+prev.encode()).digest(len(c))
    try:return zlib.decompress(bytes(a^b for a,b in zip(c,k))).decode()
    except zlib.error:return None
def load(n):
    t=open(B+f'r{n}.html',encoding='utf8').read()
    return [{o['name']:o.get('json',o) for o in json.loads(m)} for m in re.findall(r'<script type="application/json">(.*?)</script>',t,re.S)]
def show(n,lim0=1500):
    t=open(B+f'r{n}.html',encoding='utf8').read()
    def f(m):
        out=''
        J=json.loads(m[1])
        nb=0
        for o in J:
            nb+='base64' in o
            if 'base64' in o and nb>3 and len(J)>12:continue
            out+=f"\n[{o['name']}] keys={[k for k in o]}\n"
            v=o.get('json',o)
            for k,x in (v.items() if isinstance(v,dict) else [('',v)]):
                s=json.dumps(x,ensure_ascii=False,separators=(',',':'));lim=lim0 if k!='base64' else 120;out+=f'  {k}: {s[:lim]}'+(f' ...{len(s)} n={len(x)}' if len(s)>lim else '')+'\n'
        return out+f'({nb} base64 files)'*(nb>3)+'\n'
    t=re.sub(r'<script type="application/json">(.*?)</script>',f,t,flags=re.S)
    print(html.unescape(re.sub(r'</?(article|pre|h2|title|p)[^>]*>','\n',t)))
def go(n,ans,lim=1500):
    for a,c in zip(ans,load(n) if n else []):
        for o in c.values():
            if isinstance(o,dict) and 'answer_sha256' in o:print('sha',hashlib.sha256(a.encode()).hexdigest()==o['answer_sha256'])
    p=dec(n+1,'\n'.join(ans))
    if p is None:print('REJECTED',n,ans);return False
    json.dump(ans,open(B+f'ans{n}.json','w'));open(B+f'r{n+1}.html','w',encoding='utf8',newline='').write(p)
    print('OPENED',n+1,len(p));show(n+1,lim);return True
