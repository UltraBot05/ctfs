import sys,json,time,os,urllib.request,urllib.error,base64
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from route import route
W=os.path.dirname(os.path.abspath(__file__));U='http://20.207.193.56:8790'
SF=W+'/session.json';LIM=int(sys.argv[2]);pts=route(sys.argv[1])
st=json.load(open(SF)) if os.path.exists(SF) else {'cookie':None}
def post(p,b):
    h={'Content-Type':'application/json'}
    if st['cookie']:h['Cookie']=st['cookie']
    for i in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(U+p,json.dumps(b).encode(),h),timeout=15) as r:
                c=r.headers.get('Set-Cookie')
                if c: st['cookie']=c.split(';')[0]
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in(401,409):
                print('HTTP',e.code,e.read()[:200],flush=True);return None
            print('HTTP',e.code,e.read()[:200],flush=True);time.sleep(2)
        except OSError as e: print('net',e,flush=True);time.sleep(2)
    raise SystemExit('gave up')
seen=set()
def note(s):
    for l in s['labels']:
        k=json.dumps(l,sort_keys=True)
        if k in seen: continue
        seen.add(k);open(W+'/labels.jsonl','a').write(json.dumps({'progress':s['progress'],'t':time.time(),**l})+'\n')
        open(f"{W}/label_{s['progress']:02d}_{l['id']}.png",'wb').write(base64.b64decode(l['png']))
        print('LABEL',s['progress'],l['id'],l['x'],l['y'],l['z'],flush=True)
    st['progress']=s['progress'];json.dump(st,open(SF,'w'))
s=post('/api/session',{});note(s);print({k:v for k,v in s.items() if k!='labels'},flush=True)
last=time.time();cl=lambda v:max(-1,min(1,v));n=0
def move(tx,ty,tz):
    global s,last,n
    time.sleep(max(0,.1-(time.time()-last)))
    dt=min(.25,max(.05,time.time()-last));last=time.time()
    p=s['position'];dx,dz=(tx-p[0])/(12*dt),(tz-p[2])/(12*dt);m=max(1,(dx*dx+dz*dz)**.5)
    r=post('/api/move',{'direction':[dx/m,cl((ty-p[1])/(8*dt)),dz/m],'checkpoint':s['checkpoint']})
    s=r or post('/api/session',{});note(s);n+=1
    if n<=8 or n%150==0: print(n,round(time.time()-T,1),[round(v,2) for v in s['position']],s['progress'],s['dwell'],flush=True)
T=time.time();ys=80
while s['progress']<min(LIM,s['total']):
    i=s['progress'];x,z=pts[i][0]+.5,pts[i][1]+.5;t0=time.time()
    try: ys=json.load(open(W+'/heights.json'))[str(i)]
    except (OSError,KeyError,ValueError): ys=80
    while max(abs(s['position'][0]-x),abs(s['position'][2]-z))>.3 and s['progress']==i: move(x,ys,z)
    # ponytail: blind Y sweep, stops at first dwell>0
    for ty in (ys,ys+12,ys-12,140,50,320,-63):
        while s['progress']==i and abs(s['position'][1]-ty)>.3 and not s['dwell']: move(x,ty,z)
    if s['progress']==i and not s['dwell']: raise SystemExit(f'no dwell at {i} {pts[i]}')
    y=s['position'][1]
    while s['progress']==i and s['dwell']: move(x,y,z)
    if s['progress']>i: print('OK',i+1,pts[i],'y',round(y,1),'t',round(time.time()-t0,1),flush=True)
print('done',s['progress'],flush=True)
