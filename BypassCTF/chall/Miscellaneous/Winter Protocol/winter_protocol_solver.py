#!/usr/bin/env python3
# Winter Protocol (BYPASS CTF) -- complete standalone archive solver.
# Usage: python winter_protocol_solver.py Winter_Protocol.txt
# Dependencies: numpy, scipy, pillow (all other modules are standard library).
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import json,base64,zlib,hashlib,sys
from pathlib import Path
lines=Path(sys.argv[1] if len(sys.argv)>1 else 'Winter_Protocol.txt').read_text(encoding='utf-8').splitlines()
h=json.loads(lines[0])
dp={(0,0):(0,())}
for layer in h['layers']:
    nd={}
    for (node,cost),(reward,path) in dp.items():
        for a,b,c,r in layer:
            if a!=node or cost+c>h['budget']:continue
            k=(b,cost+c)
            v=(reward+r,path+(b,))
            if k not in nd or (-v[0],v[1])<(-nd[k][0],nd[k][1]):nd[k]=v
    dp=nd
(node,cost),(reward,path)=min(dp.items(),key=lambda kv:(-kv[1][0],kv[1][1]))
prev=''.join(g[i] for g,i in zip(h['glyphs'],path))
print('dispatch',prev,'cost',cost,'reward',reward,flush=True)
def decrypt(seq,prev):
    n,enc=lines[seq].split('|',1)
    assert int(n)==seq
    ct=base64.b85decode(enc)
    key=hashlib.shake_256(b'WP'+seq.to_bytes(4,'big')+prev.encode()).digest(len(ct))
    return zlib.decompress(bytes(a^b for a,b in zip(ct,key))).decode()
from collections import defaultdict
from functools import lru_cache
def carry(c):
    d=c['observations'][0]['json']; p=d['p']
    x,y=d['probes'][0]
    for u,v in d['probes'][1:]:
        if u[0]!=x[0]:
            a=(v[0]-y[0])*pow(u[0]-x[0],-1,p)%p;break
    bs=(y[0]-a*x[0])%p
    s=(y[1]-a*x[1]-bs-5*x[0]-y[0])*pow(2,-1,p)%p
    b=(bs-s)%p
    out=[]
    for y in d['target']:
        x=(y-b-s)*pow(a,-1,p)%p
        out.append(x)
        s=(3*s+5*x+y)%p
    ans=bytes(out).decode('ascii')
    assert hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']
    return ans
def mosaic(c):
    obs=c['observations']; card=obs[0]['json']; n=card['size']; t=card['threshold']
    ids=[]; E=[]
    for o in obs[1:]:
        id=Path(o['name']).stem; ids.append(id)
        raw=base64.b64decode(o['base64']).split(b'\n',3)[3]
        m=24
        pix=[[raw[(i*m+j)*3:(i*m+j+1)*3] for j in range(m)] for i in range(m)]
        e=[pix[0][1:-1],[row[-1] for row in pix[1:-1]],pix[-1][-2:0:-1],[row[0] for row in pix[-2:0:-1]]]
        e=[tuple(x for p in edge for x in p) for edge in e]
        # rotate clockwise, top becomes right
        E.extend([tuple(e[(j-k)%4] for j in range(4)) for k in range(4)])
    dark=[tuple(max(e)<=6 for e in edges) for edges in E]
    rev=lambda edge: tuple(x for i in range(len(edge)-3,-1,-3) for x in edge[i:i+3])
    matches=[[set() for _ in E] for _ in range(4)]
    for i,edges in enumerate(E):
        for s,e in enumerate(edges):
            if dark[i][s]:continue
            opp=(s+2)%4
            for j,other in enumerate(E):
                if i//4==j//4 or dark[j][opp]:continue
                if sum(abs(a-b) for a,b in zip(e,rev(other[opp])))<=t:
                    matches[s][i].add(j)
    domains=[]
    for i in range(n*n):
        r,col=divmod(i,n)
        bounds=(r==0,col==n-1,r==n-1,col==0)
        domains.append({j for j,b in enumerate(dark) if b==bounds and (i!=0 or ids[j//4]==card['anchor'])})
    board=[]
    def dfs(i,used):
        if i==n*n:return True
        r,col=divmod(i,n)
        cand=domains[i]
        if r:cand=cand & matches[2][board[i-n]]
        if col:cand=cand & matches[1][board[i-1]]
        for j in cand:
            bit=1<<(j//4)
            if used&bit:continue
            board.append(j)
            # prune if upcoming right/down has no unused matching option
            u=used|bit
            if (col==n-1 or any(not u&(1<<(k//4)) for k in domains[i+1]&matches[1][j])) and (r==n-1 or any(not u&(1<<(k//4)) for k in domains[i+n]&matches[2][j])):
                if dfs(i+1,u):return True
            board.pop()
        return False
    assert dfs(0,0)
    return ','.join(f'{ids[j//4]}:{j%4}' for j in board)
def road(c):
    import numpy as np
    from scipy.optimize import linprog
    d=c['observations'][0]['json']
    idx={tuple(sorted(e)):i for i,e in enumerate(d['edges'])}
    n=len(idx); m=len(d['itineraries'])
    A=np.zeros((m,n)); y=[]
    for i,(route,total) in enumerate(d['itineraries']):
        for a,b in zip(route,route[1:]):A[i,idx[tuple(sorted((a,b)))]]+=1
        y.append(total)
    y=np.array(y)
    I=np.eye(m)
    lp=linprog(np.r_[np.zeros(n),np.ones(m)],A_ub=np.block([[A,-I],[-A,-I]]),b_ub=np.r_[y,-y],bounds=[(2,41)]*n+[(0,None)]*m,method='highs')
    x=np.rint(lp.x[:n]).astype(int)
    ans=','.join(map(str,x))
    assert hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256'],(x, sum(A@x!=y))
    return ans
def network(c):
    import numpy as np
    from scipy.optimize import linprog
    from collections import Counter
    d=c['observations'][0]['json']; nodes=d['nodes']; n=len(nodes)
    perm=Counter(tuple(a.index(z) for z in b) for a,b in d['label_calibration']).most_common(1)[0][0]
    A=np.array([p['probe'] for p in d['probe_tests']]); Y=np.array([p['measured'] for p in d['probe_tests']]); m=len(A)
    I=np.eye(m); mat=np.block([[A,-I],[-A,-I]])
    adj=np.zeros((n,n),int)
    for i,j in enumerate(perm):
        y=Y[:,i]
        bounds=[(0,0) if k==j else (0,1) for k in range(n)]+[(0,None)]*m
        lp=linprog(np.r_[np.zeros(n),np.ones(m)],A_ub=mat,b_ub=np.r_[y,-y],bounds=bounds,method='highs')
        x=np.rint(lp.x[:n]).astype(int)
        assert sum(A@x!=y)<=d['max_corrupt_per_channel']
        adj[j]=x
    assert (adj==adj.T).all()
    return ','.join(f'{nodes[i]}>{nodes[j]}' for i in range(n) for j in range(i+1,n) if adj[i,j])+'|'+','.join(map(str,perm))
def quiet(c):
    import numpy as np
    obs={o['name']:o for o in c['observations']}
    d=obs['receiver.json']['json']
    cap=np.frombuffer(base64.b64decode(obs['capture.i16']['base64']),dtype='<i2').astype(float)
    pilot=np.frombuffer(base64.b64decode(obs['pilot.i16']['base64']),dtype='<i2')
    runs=np.diff(np.r_[0,np.where(np.diff(pilot)!=0)[0]+1,len(pilot)])
    timings=[(b,p) for b in d['base_candidates'] for p in d['extra_period_candidates'] if all(r==b+(i%p==0) for i,r in enumerate(runs,1))]
    sync=np.array([1 if b=='1' else -1 for b in d['sync']])
    codes=np.array(d['chip_candidates']); nc=codes.shape[1]
    nwords=d['payload_bytes']*2
    nchips=(len(sync)+7*nwords)*nc
    start,end=d['start_interval']
    candidates=[]
    for b,p in timings:
        widths=b+(np.arange(1,nchips+1)%p==0)
        for ci,code in enumerate(codes):
            pattern=np.repeat((sync[:,None]*code).ravel(),widths[:len(sync)*nc])
            corr=np.correlate(cap[start:end+len(pattern)],pattern,'valid')
            for k in np.argsort(abs(corr))[-12:]:
                candidates.append((abs(corr[k]),start+k,ci,1 if corr[k]>0 else -1,widths))
    for score,st,ci,sign,widths in sorted(candidates,key=lambda x:-x[0]):
        ends=st+np.r_[0,np.cumsum(widths)]
        if ends[-1]>len(cap):continue
        cumulative=np.r_[0,np.cumsum(cap)]
        chips=np.diff(cumulative[ends])/widths
        bits=(chips.reshape(-1,nc) @ codes[ci]*sign>0).astype(int)
        if sum(bits[:len(sync)]!=(sync>0))>2:continue
        cw=bits[len(sync):].reshape(7,nwords).T.copy()
        vals=[]
        for w in cw:
            syndrome=(w[0]^w[2]^w[4]^w[6])+2*(w[1]^w[2]^w[5]^w[6])+4*(w[3]^w[4]^w[5]^w[6])
            if syndrome:w[syndrome-1]^=1
            vals.append(int(w[2]*8+w[4]*4+w[5]*2+w[6]))
        raw=bytes(a*16+b for a,b in zip(vals[::2],vals[1::2]))
        if zlib.crc32(raw[:-4])==int.from_bytes(raw[-4:],'big'):
            return raw[:-4].decode('ascii')
    raise ValueError('no valid CRC')
def factory(c):
    d=c['observations'][0]['json']; jobs=d['jobs']; n=len(jobs); m=d['machines']
    best=sum(t for job in jobs for _,t in job)+1; bestpath=None
    seen=set()
    # Depth-first visited in lex order, prune states unable to improve.
    def dfs(pos,jr,mr,path):
        nonlocal best,bestpath
        if len(path)==sum(map(len,jobs)):
            v=max(mr)
            if v<best:best,bestpath=v,path
            return
        if max([jr[i]+sum(t for _,t in jobs[i][pos[i]:]) for i in range(n)]+[mr[k]+sum(t for i in range(n) for mach,t in jobs[i][pos[i]:] if mach==k) for k in range(m)])>=best:return
        state=(pos,jr,mr)
        if state in seen:return
        seen.add(state)
        for i in range(n):
            if pos[i]==len(jobs[i]):continue
            mach,t=jobs[i][pos[i]]
            e=max(jr[i],mr[mach])+t
            pp=list(pos);jj=list(jr);mm=list(mr)
            pp[i]+=1;jj[i]=e;mm[mach]=e
            dfs(tuple(pp),tuple(jj),tuple(mm),path+(i,))
    dfs((0,)*n,(0,)*n,(0,)*m,())
    return str(best)+'|'+','.join(map(str,bestpath))
def adjacent(c):
    d=c['observations'][0]['json']
    inv={b:a for _,a,b in d['probes']}
    return ','.join(str(inv[t]) for t in d['target'])
def mixed(c):
    d=c['observations'][0]['json']; bases=d['bases']
    def digits(v):
        out=[]
        for b in bases:v,r=divmod(v,b);out.append(r)
        return out
    orig=list(zip(*(digits(v) for v,_ in d['probes'])))
    exp=list(zip(*(x for _,x in d['probes'])))
    perm=[exp.index(col) for col in orig]
    ans=0
    for b,i in reversed(list(zip(bases,perm))):ans=ans*b+d['target'][i]
    return str(ans)
def pendulum(c):
    import numpy as np
    from collections import Counter
    d=c['observations'][0]['json']
    R=lambda k:range(d[k][0],d[k][1]+1)
    x0,v0=np.meshgrid(list(R('initial_x_bounds')),list(R('initial_v_bounds')))
    x0=x0.ravel();v0=v0.ravel()
    ticks=[r['tick'] for r in d['readings']]; vals=[r['sensor'] for r in d['readings']]
    for div in R('divisors'):
        x=x0.copy();v=v0.copy()
        for impulse in d['impulses']:
            v+=impulse-x//div;x+=v
        for i in np.where((x==d['final_position'])&(v>=d['final_velocity_bounds'][0])&(v<=d['final_velocity_bounds'][1]))[0]:
            xx=int(x0[i]);vv=int(v0[i]); positions=[]
            for impulse in d['impulses']:
                vv+=impulse-xx//div;xx+=vv;positions.append(xx)
            for k in R('clock_shifts'):
                for offset in (0,-1):
                    if min(ticks)+k+offset<0 or max(ticks)+k+offset>=len(positions):continue
                    for gain in d['gain_options']:
                        diffs=[val-gain*positions[t+k+offset] for t,val in zip(ticks,vals)]
                        bias,count=Counter(diffs).most_common(1)[0]
                        if count==len(vals)-d['corrupt_count'] and bias in R('bias_bounds'):
                            return ','.join(map(str,(x0[i],v0[i],div,vv,k,gain,bias)))+'|'+','.join(map(str,sorted(t for t,b in zip(ticks,diffs) if b!=bias)))
    raise ValueError('no pendulum solution')
def state_echo(c):
    d=c['observations'][0]['json']; r=c['observations'][1]['json']
    states=d['states']; alphabet=d['input_symbols']; traces=d['traces']
    out={(t['start'],t['inputs'][0]):t['outputs'][0] for t in traces}
    nxt={}
    for s in states:
        for a in alphabet:
            group=[t for t in traces if t['start']==s and t['inputs'][0]==a and len(t['inputs'])>=2]
            scores={z:sum(out[z,t['inputs'][1]]==t['outputs'][1] for t in group) for z in states}
            nxt[s,a]=max(scores,key=scores.get)
    table='\n'.join(f'{s},{a},{out[s,a]},{nxt[s,a]}' for s in states for a in alphabet)
    st=r['initial']; msg=''
    for b in r['encoded']:
        a=next(a for a in alphabet if out[st,a]==b)
        msg+=a;st=nxt[st,a]
    assert st==r['terminal'] and zlib.crc32(msg.encode())==r['crc32']
    return msg+'|'+hashlib.sha256(table.encode()).hexdigest()
def cargo(c):
    d=c['observations'][0]['json']; w=d['weights']; n=len(w); cap=d['capacity']; bad=[0]*n
    for a,b in d['incompatibilities']:bad[a]|=1<<b;bad[b]|=1<<a
    valid=[[] for _ in w]
    def gen(i,mask,weight,items):
        if mask:valid[items[0]].append((mask,items))
        for j in range(i,n):
            if weight+w[j]<=cap and not bad[j]&mask:gen(j+1,mask|1<<j,weight+w[j],items+(j,))
    gen(0,0,0,())
    @lru_cache(None)
    def dp(mask):
        if not mask:return 0,()
        i=(mask&-mask).bit_length()-1
        return min((cnt+1,(items,)+rest) for m,items in valid[i] if m&mask==m for cnt,rest in [dp(mask^m)])
    cnt,groups=dp((1<<n)-1)
    return str(cnt)+'|'+';'.join(','.join(map(str,g)) for g in groups)
def transit(c):
    import heapq
    d=c['observations'][0]['json']; nodes=d['nodes']; checkpoints=d['checkpoints']+[nodes[-1]]
    adj=defaultdict(list); fullmask=0
    for e in d['edges']:
        adj[e[1]].append(e);fullmask|=1<<e[7]
    # Every edge goes forward; routes cannot jump past a checkpoint.
    @lru_cache(None)
    def lb(node):
        if node==nodes[-1]:return 0
        goal=next(x for x in checkpoints if x>node)
        return min((e[3]+lb(e[2]) for e in adj[node] if e[2]<=goal),default=10**9)
    heap=[]; seen={}
    def push(node,t,en,risk,color,mask,used,cost,path,voucher):
        if en>d['energy'] or risk>d['risk'] or t>d['deadline']:return
        key=(node,t,en,risk,color,mask,used); val=(cost,path,voucher)
        if key in seen and seen[key]<=val:return
        seen[key]=val
        bound=cost+lb(node)-(0 if used else d['permit_discount'])
        heapq.heappush(heap,(bound,cost,t,path,voucher,key))
    push(nodes[0],0,0,0,-1,0,False,0,(nodes[0],),'')
    best=None
    while heap:
        bound,cost,t,path,voucher,key=heapq.heappop(heap)
        if best and bound>best[0]:break
        if seen[key]!=(cost,path,voucher):continue
        node,t,en,risk,color,mask,used=key
        if node==nodes[-1]:
            if used and mask==fullmask:
                val=(cost,t,path,voucher)
                if best is None or val<best:best=val
            continue
        goal=next(x for x in checkpoints if x>node)
        for eid,_,dest,toll,dur,eng,rs,col,p,phase,span in adj[node]:
            if dest>goal:continue
            mod=(t-phase)%p; arrival=t+(0 if mod<span else p-mod)+dur
            fee=d['change_fee'] if color!=-1 and col!=color else 0
            push(dest,arrival,en+eng,risk+rs,col,mask|1<<col,used,cost+toll+fee,path+(dest,),voucher)
            if not used and node>=checkpoints[0] and col==d['permit_color']:
                push(dest,arrival,en+eng,risk+rs,col,mask|1<<col,True,cost+max(0,toll-d['permit_discount'])+fee,path+(dest,),eid)
    assert best
    cost,t,path,eid=best
    return '>'.join(path)+f'|{eid}|{cost}|{t}'
def walking(c):
    from itertools import permutations
    d=c['observations'][0]['json']; grid=d['base']; h=len(grid); w=len(grid[0])
    for dirs in permutations([(0,1),(1,0),(0,-1),(-1,0)]):
        for y in range(h):
            for x in range(w):
                xx,yy=x,y; errs=(grid[yy][xx]!=d['observations'][0])
                for move,obs in zip(d['moves'],d['observations'][1:]):
                    dx,dy=dirs[move];xx+=dx;yy+=dy
                    if not(0<=xx<w and 0<=yy<h):break
                    errs+=grid[yy][xx]!=obs
                    if errs>7:break
                else:
                    if errs==7:
                        ans=f'{x},{y}|{xx},{yy}'
                        if hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']:return ans
    raise ValueError('no walk')
def differential(c):
    import struct
    obs=c['observations']; card=next(o['json'] for o in obs if 'json' in o)
    frames=defaultdict(list)
    for o in obs:
        if 'base64' not in o:continue
        raw=base64.b64decode(o['base64'])
        if len(raw)<12:continue
        seq,parent,num,crc=struct.unpack('>HIHI',raw[:12])
        if len(raw)!=12+num:continue
        last=0;data=bytearray();key=(parent^seq*41)&255
        for b in raw[12:]:
            last=b^last^key;data.append(last)
        if zlib.crc32(data)==crc:frames[(seq,parent)].append((bytes(data),crc))
    def dfs(seq,parent,raw):
        if len(raw)==card['size']:
            if parent==card['terminal_crc'] and hashlib.sha256(raw).hexdigest()==card['archive_sha256']:return raw
            return
        if len(raw)>card['size']:return
        for data,crc in frames[seq,parent]:
            out=dfs(seq+1,crc,raw+data)
            if out:return out
    raw=dfs(0,0,b'') or dfs(1,0,b'')
    assert raw
    return raw[256:304].decode('ascii')
def residue(c):
    from itertools import combinations
    from math import prod
    cap,cal=[o['json'] for o in c['observations']]
    if 'records' not in cap:cap,cal=cal,cap
    captures={o['channel']:o['captured'] for o in cap['records']}
    channels=[]; ps=[]; rs=[]
    for ch in cal['channels']:
        p=ch['modulus'];tests=ch['test_vectors']
        for (x,y),(u,v) in combinations(tests,2):
            if (x-u)%p==0:continue
            a=(y-v)*pow(x-u,-1,p)%p;b=(y-a*x)%p
            if a and sum((a*x+b)%p==y for x,y in tests)==len(tests)-2:break
        else:raise ValueError('calibration')
        id=ch['channel'];channels.append(id);ps.append(p);rs.append((captures[id]-b)*pow(a,-1,p)%p)
    k=1
    while prod(sorted(ps)[:k])<2**cap['bit_limit']:k+=1
    for inds in combinations(range(k+cap['faults']),k):
        v=0;m=1
        for i in inds:
            p=ps[i];v+=m*((rs[i]-v)*pow(m,-1,p)%p);m*=p
        if v>=2**cap['bit_limit']:continue
        bad=[name for name,p,r in zip(channels,ps,rs) if v%p!=r]
        if len(bad)==cap['faults'] and hashlib.sha256(v.to_bytes((cap['bit_limit']+7)//8,'big')).hexdigest()==cap['sha256']:
            return str(v)+'|'+','.join(sorted(bad))
    raise ValueError('no CRT')
def spectrum(c):
    d=c['observations'][0]['json']; costs=d['costs'];n=len(costs); adj=[set() for _ in costs]
    for a,b in d['edges']:adj[a].add(b);adj[b].add(a)
    best=(10**9,()); ass=[-1]*n
    def dfs(dom,tot):
        nonlocal best
        if not dom:
            best=min(best,(tot,tuple(ass)));return
        if tot+sum(min(costs[i][k] for k in ks) for i,ks in dom.items())>best[0]:return
        i=min(dom,key=lambda i:(len(dom[i]),-len(adj[i]),i))
        for k in sorted(dom[i],key=lambda k:(costs[i][k],k)):
            new={j:(s-{k} if j in adj[i] else s) for j,s in dom.items() if j!=i}
            if any(not v for v in new.values()):continue
            ass[i]=k;dfs(new,tot+costs[i][k]);ass[i]=-1
    dfs({i:set(range(4)) for i in range(n)},0)
    return str(best[0])+'|'+''.join(map(str,best[1]))
def glass(c):
    import numpy as np
    from PIL import Image
    from io import BytesIO
    from itertools import product
    obs={o['name']:o for o in c['observations']};card=obs['plate-card.json']['json']; parts=defaultdict(set)
    def image(name):return np.asarray(Image.open(BytesIO(base64.b64decode(obs[name]['base64']))).convert('RGB'))[:,:,::-1]
    for i in range(4):
        ref=image(f'plate-{i}-reference.bmp');ex=image(f'plate-{i}-exposed.bmp')
        coords=[np.argwhere(np.all(ref==color,axis=2)) for color in card['fiducial_bgr']]
        for o,a,b in product(*coords):
            u=a-o;v=b-o
            if np.count_nonzero(u)!=1 or np.count_nonzero(v)!=1 or u@v!=0 or u@u!=v@v:continue
            cells=[(x,y,o+x*u+y*v) for y in range(1,16) for x in range(1,16)]
            if any(not (0<=r<ref.shape[0] and 0<=s<ref.shape[1]) for _,_,(r,s) in cells):continue
            for k in range(3):
                bits=[int((ref[r,s,(x+2*y+k)%3]^ex[r,s,(x+2*y+k)%3])&1) for x,y,(r,s) in cells]
                raw=np.packbits(bits).tobytes()[:card['frame_bytes']]
                if raw[0]<3 and raw[1]==20 and zlib.crc32(raw[:22])==int.from_bytes(raw[22:26],'big'):
                    parts[raw[0]].add(raw[2:22])
    for fragments in product(*(parts[i] for i in range(3))):
        raw=b''.join(fragments)
        if zlib.crc32(raw)==card['combined_crc32']:return raw.decode('ascii')
    raise ValueError('no plates')
def syntax(c):
    d=c['observations'][0]['json']; ts=d['terminals']; rules=defaultdict(list)
    for a,b,c,w in d['rules']:rules[a].append((b,c,w))
    @lru_cache(None)
    def dp(a,i,j):
        if j==i+1:return d['leaf_costs'][a][ts[i]],f'{a}({ts[i]})'
        return min(((x+y+w,f'{a}({l},{r})') for b,c,w in rules[a] for k in range(i+1,j) for x,l in [dp(b,i,k)] for y,r in [dp(c,k,j)]),default=(10**9,''))
    cost,tree=dp(d['root'],0,len(ts))
    return f'{cost}|{tree}'
def modsolve(rows,p):
    rows=[list(map(lambda x:x%p,row)) for row in rows]; n=len(rows[0])-1;k=0; piv=[]
    for j in range(n):
        i=next((i for i in range(k,len(rows)) if rows[i][j]),None)
        if i is None:continue
        rows[k],rows[i]=rows[i],rows[k]
        a=pow(rows[k][j],-1,p);rows[k]=[v*a%p for v in rows[k]]
        for i in range(len(rows)):
            if i!=k and rows[i][j]:
                a=rows[i][j];rows[i]=[(u-a*v)%p for u,v in zip(rows[i],rows[k])]
        piv.append(j);k+=1
    assert all(any(row[:-1]) or not row[-1] for row in rows)
    x=[0]*n
    for i,j in enumerate(piv):x[j]=rows[i][-1]
    return x
def shares(c):
    d=c['observations'][0]['json'];p=d['p']; t=9;deg=11
    lookup={((x*x+17*x+9)%p,(x**3+3*x)%p):x for x in range(1,101)}
    rows=[]
    for u,v,y in d['shares']:
        x=lookup[u,v];powers=[pow(x,i,p) for i in range(deg+t+1)]
        rows.append(powers+[-y*z for z in powers[:t]]+[y*powers[t]])
    sol=modsolve(rows,p);q=sol[:deg+t+1];e=sol[deg+t+1:]+[1]
    coeff=[0]*(deg+1)
    for i in range(deg,-1,-1):
        coeff[i]=q[i+t]
        for j in range(t+1):q[i+j]=(q[i+j]-coeff[i]*e[j])%p
    assert not any(q)
    return ','.join(map(str,coeff))
def halfround(c):
    d=c['observations'][0]['json']; F={};G={}
    for x,y in d['probes']:
        l,r=divmod(x,16);u,v=divmod(y,16)
        F[r]=l^u;G[u]=r^v
    out=[]
    for y in d['target']:
        u,v=divmod(y,16);r=v^G[u];l=u^F[r];out.append(l*16+r)
    return bytes(out).decode('ascii')
def prism(c):
    import numpy as np,random
    from collections import Counter
    d,r=[o['json'] for o in c['observations']]
    p=d['modulus']; perm=Counter(tuple(t['canonical'].index(v) for v in t['exported']) for t in d['channel_labels']).most_common(1)[0][0]
    inv=np.argsort(perm)
    A=np.array([s['stimulus']+[1] for s in d['samples']])
    B=np.array([s['exported'] for s in d['samples']])[:,inv]
    rng=random.Random(123)
    def gauss(M,Y):
        mat=np.column_stack((M,Y)).copy()%p;n=M.shape[1]
        for j in range(n):
            piv=next((i for i in range(j,len(mat)) if mat[i,j]),None)
            if piv is None:return None
            mat[[j,piv]]=mat[[piv,j]]
            mat[j]=mat[j]*pow(int(mat[j,j]),-1,p)%p
            for i in range(len(mat)):
                if i!=j:mat[i]=(mat[i]-mat[i,j]*mat[j])%p
        return mat[:n,n:]
    for _ in range(10000):
        idx=rng.sample(range(len(A)),7);coef=gauss(A[idx],B[idx])
        if coef is None:continue
        bad=np.any(A@coef%p!=B,axis=1)
        if sum(bad)==9:break
    else:raise ValueError('prism calibration')
    M=coef[:-1];bias=coef[-1];feedback=np.array(r['initial_feedback'])
    msg=''
    for block in r['blocks']:
        y=np.array(block)[inv]
        v=gauss(M.T,((y-bias)%p)[:,None]).ravel()
        msg+=''.join(r['alphabet'][i] for i in (v-feedback)%p);feedback=y
    assert zlib.crc32(msg.encode())==r['crc32']
    return msg+'|'+','.join(sorted(s['id'] for s,b in zip(d['samples'],bad) if b))
def orphan(c):
    d=c['observations'][0]['json'];p=d['p'];n=9
    for stream in d['probes']:
        try:a=modsolve([stream[i:i+n+1] for i in range(len(stream)-n)],p)
        except AssertionError:continue
        if a[0] and sum(all(sum(a[j]*s[i+j] for j in range(n))%p==s[i+n] for i in range(len(s)-n)) for s in d['probes'])>=11:break
    x=d['terminal'][:]
    for _ in range(120-len(x)):
        x.insert(0,(x[n-1]-sum(a[j]*x[j-1] for j in range(1,n)))*pow(a[0],-1,p)%p)
    return ','.join(map(str,x[:n]))
def matching(c):
    from collections import Counter
    left,right=[o['json'] for o in c['observations']]
    cal=right['calibration']
    # each output axis is one signed input axis plus an offset
    transforms=[]
    for j in range(5):
        opts=[]
        for i in range(5):
            for sign in (1,-1):
                o,n=Counter(b[j]-sign*a[i] for a,b in cal).most_common(1)[0]
                opts.append((n,i,sign,o))
        _,i,sign,o=max(opts);transforms.append((i,sign,o))
    pairs=[]
    for row in left['records']:
        a=row['signature'];v=[sign*a[i]+o for i,sign,o in transforms]
        matches=[r['id'] for r in right['records'] if sum(x==y for x,y in zip(r['signature'],v))>=4]
        assert len(matches)==1
        pairs.append(row['id']+':'+matches[0])
    return ','.join(sorted(pairs))
def oblique(c):
    import numpy as np
    from itertools import combinations
    d=c['observations'][0]['json']; mats={}; bad=[]
    for f in range(4):
        rec=[r for r in d['calibration'] if r[1]==f]
        A=np.array([[x,y,1] for _,_,x,y,_,_ in rec]); B=np.array([r[4:] for r in rec])
        for ids in combinations(range(len(rec)),3):
            try:coef=np.linalg.solve(A[list(ids)],B[list(ids)])
            except np.linalg.LinAlgError:continue
            mat=np.rint(coef).astype(int)
            errs=np.any(A@mat!=B,axis=1)
            if sum(errs)==6:break
        else:raise ValueError('affine')
        mats[f]=mat;bad.extend(r[0] for r,e in zip(rec,errs) if e)
    ids=[];coords=[];rs=[]
    for id,f,x,y,r in d['ranges']:
        ids.append(id);coords.append(np.array([x,y,1])@mats[f]);rs.append(r)
    A=np.array(coords);R=np.array(rs);D=np.sum(A*A,axis=1)-R
    for i,j,k in combinations(range(len(A)),3):
        U=2*(A[[j,k]]-A[i]);V=D[[j,k]]-D[i]
        try:pt=np.rint(np.linalg.solve(U,V)).astype(int)
        except np.linalg.LinAlgError:continue
        errs=np.sum((A-pt)**2,axis=1)!=R
        if sum(~errs)==24:
            return ','.join(map(str,pt))+'|'+','.join(sorted(bad))+'|'+','.join(sorted(id for id,e in zip(ids,errs) if e))
    raise ValueError('range')
def projection(c):
    import numpy as np
    from scipy.optimize import linprog,milp,Bounds,LinearConstraint
    d=c['observations'][0]['json']; w,h=d['width'],d['height']; n=w*h
    A=np.array([r['mask'] for r in d['measurements']]); y=np.array([r['reading'] for r in d['measurements']]);m=len(y)
    E=np.array([[int(i//w==j) for i in range(n)] for j in range(h)]+[[int(i%w==j) for i in range(n)] for j in range(w)])
    v=d['row_totals']+d['column_totals'];I=np.eye(m)
    lp=linprog(np.r_[np.zeros(n),np.ones(m)],A_ub=np.block([[A,-I],[-A,-I]]),b_ub=np.r_[y,-y],A_eq=np.c_[E,np.zeros((len(E),m))],b_eq=v,bounds=[(0,d['max_cell'])]*n+[(0,None)]*m,method='highs')
    x=np.rint(lp.x[:n]).astype(int)
    if sum(A@x!=y)!=7 or not (E@x==v).all():
        # Big-M binary fault indicators instead of magnitude of the residual.
        M=abs(y)+d['max_cell']*np.abs(A).sum(axis=1)+1
        res=milp(np.r_[np.zeros(n),np.ones(m)],integrality=np.ones(n+m),bounds=Bounds(0,np.r_[np.full(n,d['max_cell']),np.ones(m)]),constraints=[LinearConstraint(np.block([[A,-np.diag(M)],[-A,-np.diag(M)]]),-np.inf,np.r_[y,-y]),LinearConstraint(np.c_[E,np.zeros((len(E),m))],v,v)])
        x=np.rint(res.x[:n]).astype(int)
    bad=[r['id'] for r,b in zip(d['measurements'],A@x!=y) if b]
    assert len(bad)==7
    return ''.join(map(str,x))+'|'+','.join(sorted(bad))
def alignment(c):
    d=c['observations'][0]['json']; a,b=d['first'],d['second']; n,m=len(a),len(b)
    @lru_cache(None)
    def dp(i,j):
        if i==n and j==m:return 0,''
        opts=[]
        if i<n:
            cost,s=dp(i+1,j);opts.append((cost+d['deletion'][a[i]],'D'+s))
        if j<m:
            cost,s=dp(i,j+1);opts.append((cost+d['insertion'][b[j]],'I'+s))
        if i<n and j<m:
            cost,s=dp(i+1,j+1);opts.append((cost+d['substitution'][a[i]][b[j]],'M'+s))
        return min(opts)
    cost,s=dp(0,0);return f'{cost}|{s}'
def unglossed(c):
    from itertools import product
    d,r=[o['json'] for o in c['observations']]
    ex=[]
    for t in d['examples']:
        gloss=t['gloss'];s=t['encoded'];poss=[]
        for lengths in product(range(2,5),repeat=3):
            if sum(lengths)!=len(s):continue
            a,b,_=lengths;parts=[s[:a],s[a:a+b],s[a+b:]]
            if any((gloss[i]==gloss[j])!=(parts[i]==parts[j]) for i in range(3) for j in range(i)):continue
            poss.append(dict(zip(gloss,parts)))
        ex.append(poss)
    domains={}
    for poss in ex:
        for a in poss[0]:
            v={p[a] for p in poss}
            domains[a]=domains.get(a,v)&v
    while any(len(s)>1 for s in domains.values()):
        old=sum(map(len,domains.values()))
        for poss in ex:
            poss[:]=[p for p in poss if all(v in domains[a] for a,v in p.items())]
            assert poss
            for a in poss[0]:domains[a]&={p[a] for p in poss}
        assert sum(map(len,domains.values()))<old
    table={a:next(iter(v)) for a,v in domains.items()}
    inv={v:a for a,v in table.items()};s=r['encoded'];msg=''
    while s:
        word=next(w for w in inv if s.startswith(w));msg+=inv[word];s=s[len(word):]
    assert len(msg)==r['symbol_count'] and zlib.crc32(msg.encode())==r['crc32']
    return msg+'|'+','.join(table[a] for a in d['symbols'])
def choir(c):
    import numpy as np,wave,io
    obs={o['name']:o for o in c['observations']}; d=obs['receiver-card.json']['json']
    def audio(name):
        with wave.open(io.BytesIO(base64.b64decode(obs[name]['base64']))) as w:
            a=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float).reshape(-1,2)
            return a[:,0]-a[:,1],w.getframerate()
    pilot,_=audio('pilot.wav');v,fs=audio('receiver.wav')
    edges=np.where(np.diff(np.r_[False,pilot!=0,False]))[0]; dur=np.diff(edges)[::2]
    ratio=dur[0]/d['nominal_pilot_samples'][0]
    assert abs(dur[1]/d['nominal_pilot_samples'][1]-ratio)<0.01
    freqs=np.array(d['low_nominal_hz']+d['high_nominal_hz'])/ratio
    kernels={l:np.exp(-2j*np.pi*freqs[:,None]*np.arange(l)/fs) for l in dur}
    nonzero=np.flatnonzero(v)
    first=int(nonzero[0])
    starts=list(range(max(d['start_interval'][0],first-5),min(d['start_interval'][1],first+5)+1))
    for st in starts:
        for swap in (0,1):
            pos=st;s=''
            for i in range(len(d['sync'])+d['payload_symbols']+7):
                l=dur[(i+swap)%2];seg=v[pos:pos+l];pos+=l
                if len(seg)!=l:break
                amps=abs(kernels[l]@seg)
                s+=d['alphabet'][int(np.argmax(amps[:4]))*8+int(np.argmax(amps[4:]))]
                if i<len(d['sync']) and s[-1]!=d['sync'][i]:break
            else:
                msg=s[len(d['sync']):-7]; crc=0
                for x in s[-7:]:crc=crc*32+d['alphabet'].index(x)
                if zlib.crc32(msg.encode())==crc:return msg
    raise ValueError('choir')
def sable(c):
    d=c['observations'][0]['json'];nouns={};verbs={}
    def split(s):
        words=s.split()
        return next(w[2:] for w in words if w.startswith('qu')),next(w[2:] for w in words if w.startswith('za')),next(w for w in words if not w.startswith(('qu','za')))
    for t in d['examples']:
        s,o,v=split(t['utterance']);a,b,verb,x,y,tense=t['gloss']
        if a!='?':nouns[s]=(a,b)
        if x!='?':nouns[o]=(x,y)
        if verb!='?':verbs[v]=(verb,tense)
    out=[]
    for t in d['queries']:
        s,o,v=split(t);a,b=nouns[s];x,y=nouns[o];verb,tense=verbs[v]
        out.append('-'.join((a,b,verb,x,y,tense)))
    return '|'.join(out)
def inventory(c):
    from itertools import combinations,product
    d=c['observations'][0]['json'];groups=[]
    for k,n in enumerate(d['class_counts']):
        items=[i for i in d['items'] if i['class']==k]
        groups.append([(sum(i['mass'] for i in comb),sum(i['flux'] for i in comb),tuple(i['id'] for i in comb)) for comb in combinations(items,n)])
    def combine(groups):
        for xs in product(*groups):yield sum(x[0] for x in xs),sum(x[1] for x in xs),sum((x[2] for x in xs),())
    lookup={(m,f):ids for m,f,ids in combine(groups[:2])}
    for m,f,ids in combine(groups[2:]):
        v=lookup.get((d['total_mass']-m,d['total_flux']-f))
        if v is not None:return ','.join(sorted(v+ids))
    raise ValueError('inventory')
def bitbus(c):
    d=c['observations'][0]['json']; probes=d['probes']; perm=[]
    for j in range(32):
        opts=[]
        for i in range(32):
            diff=sum(((x>>i)^(y>>j))&1 for x,y in probes)
            opts.append((diff,i,0));opts.append((len(probes)-diff,i,1))
        _,i,k=min(opts);perm.append((i,k))
    assert len({i for i,k in perm})==32
    out=b''
    for y in d['target']:
        x=sum((((y>>j)&1)^k)<<i for j,(i,k) in enumerate(perm));out+=x.to_bytes(4,'little')
    return out.decode('ascii')
def causal(c):
    from itertools import permutations
    d=c['observations'][0]['json'];N=len(d['events']);groups=d['groups']; edges=d['precedence']
    # Transitive precedence gives tighter bounds for each event.
    pred={x:set() for x in d['events']};succ={x:set() for x in d['events']}
    for a,b in edges:pred[b].add(a);succ[a].add(b)
    for _ in range(N):
        for x in pred:
            pred[x]|=set().union(*(pred[y] for y in pred[x]))
            succ[x]|=set().union(*(succ[y] for y in succ[x]))
    domains=[]
    for g in groups:
        names=sorted(g['members']);S=g['slot_sum'];W=g['weighted'];opts=[]
        for a,b in permutations(range(N),2):
            s=S-a-b;w=W-a-2*b-3*s;z=s-w
            vals=(a,b,z,w)
            if len(set(vals))!=4 or not all(len(pred[x])<=v<N-len(succ[x]) for x,v in zip(names,vals)):continue
            m=dict(zip(names,vals))
            if any(m[x]>=m[y] for x in m for y in succ[x] if y in m):continue
            opts.append((sum(1<<v for v in vals),m))
        domains.append(opts)
    def compatible(a,b):
        if a[0]&b[0]:return False
        return all(not (y in succ[x] and v>=w or x in succ[y] and w>=v) for x,v in a[1].items() for y,w in b[1].items())
    def dfs(dom,assigned):
        if not dom:
            m={k:v for _,a in assigned for k,v in a.items()}
            ans=','.join(sorted(m,key=m.get))
            if zlib.crc32(ans.encode())==d['order_crc32']:return ans
            return
        j=min(range(len(dom)),key=lambda i:len(dom[i]))
        for a in dom[j]:
            new=[[b for b in opts if compatible(a,b)] for i,opts in enumerate(dom) if i!=j]
            if all(new):
                ans=dfs(new,assigned+[a])
                if ans:return ans
    ans=dfs(domains,[]);assert ans
    return ans
def reordered(c):
    d,rs=[o['json'] for o in c['observations']]
    inv={}
    for e in d['examples']:
        for a,b in zip(e['encoded'],base64.b32encode(bytes.fromhex(e['raw'])).decode().rstrip('=')):inv[a]=b
    parts={r['order']:r['content'] for r in rs if zlib.crc32(r['content'].encode())==r['crc32']}
    s=''.join(inv[x] for i in sorted(parts) for x in parts[i]);raw=base64.b32decode(s+'='*((-len(s))%8))
    assert hashlib.sha256(raw).hexdigest()==d['archive_sha256']
    return raw[256:304].decode('ascii')
def relay(c):
    import numpy as np
    from scipy.optimize import linprog
    d=c['observations'][0]['json']; n=d['nodes']; edges=d['edges'];A=np.zeros((n,len(edges)))
    for j,(_,a,b,cap,w) in enumerate(edges):A[a,j]=1;A[b,j]=-1
    supply=np.zeros(n);supply[0]=d['demand'];supply[-1]=-d['demand']
    cost=np.array([e[4] for e in edges]);bounds=[(0,e[3]) for e in edges]
    r=linprog(cost,A_eq=A,b_eq=supply,bounds=bounds,method='highs')
    x=np.rint(r.x).astype(int);assert (A@x==supply).all()
    return str(cost@x)+'|'+','.join(sorted(f'{e[0]}:{v}' for e,v in zip(edges,x) if v))
def signedroad(c):
    import numpy as np
    from scipy.optimize import linprog
    d=c['observations'][0]['json'];rec=d['constraints'];nodes=sorted({x for a,b,_ in rec for x in (a,b)});n=len(nodes);m=len(rec)
    A=np.zeros((m,n)); y=[]
    for i,(a,b,v) in enumerate(rec):A[i,nodes.index(b)]=1;A[i,nodes.index(a)]=-1;y.append(v)
    I=np.eye(m);y=np.array(y)
    lp=linprog(np.r_[np.zeros(n),np.ones(m)],A_ub=np.block([[A,-I],[-A,-I]]),b_ub=np.r_[y,-y],bounds=[(0,0)]+[(None,None)]*(n-1)+[(0,None)]*m,method='highs')
    x=np.rint(lp.x[:n]).astype(int);assert sum(A@x!=y)==6
    return ','.join(nodes[i] for i in np.argsort(x))
def phase(c):
    from collections import Counter
    d=c['observations'][0]['json']; p=d['modulus'];nodes=d['nodes']; anchor,base=d['anchor']
    dif={}
    for e in d['readings']:
        a,b,v=e['a'],e['b'],e['delta'];dif[a,b]=v;dif[b,a]=-v%p
    phases={anchor:base}
    for b in nodes:
        if b==anchor:continue
        delta=Counter((dif[anchor,k]+dif[k,b])%p for k in nodes if k not in (anchor,b)).most_common(1)[0][0]
        phases[b]=(base+delta)%p
    # Refine via all one-hop estimates.
    for _ in range(10):
        for b in nodes:
            if b!=anchor:phases[b]=Counter((phases[a]+dif[a,b])%p for a in nodes if a!=b).most_common(1)[0][0]
    bad=[e['id'] for e in d['readings'] if (phases[e['b']]-phases[e['a']])%p!=e['delta']]
    return ','.join(str(phases[x]) for x in nodes)+'|'+','.join(sorted(bad))
def spectrum_card(c):
    import wave,io,numpy as np
    obs={o['name']:o for o in c['observations']};d=obs['terminal-card.json']['json']
    def wav(name):
        with wave.open(io.BytesIO(base64.b64decode(obs[name]['base64']))) as w:
            return np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float),w.getframerate()
    train,fs=wav('training.wav');main,_=wav('recording.wav')
    n=len(train)//len(d['training_symbols']);ratio=n/d['nominal_training_samples']
    freqs=np.array(d['nominal_frequency_candidates']); kernels={}
    def tone(seg):
        l=len(seg)
        if l not in kernels:kernels[l]=np.exp(-2j*np.pi*(freqs/ratio)[:,None]*np.arange(l)/fs)
        amps=abs(kernels[l]@seg)
        return tuple(sorted(freqs[np.argsort(amps)[-2:]]))
    book={tone(train[i*n:(i+1)*n]):s for i,s in enumerate(d['training_symbols'])};assert len(book)==32
    inv={v:k for k,v in book.items()}
    first=int(np.flatnonzero(main)[0]);N=len(d['sync'])+d['payload_symbols']+7
    for delta in d['actual_duration_delta_candidates']:
        for short in (n,n-delta,n-delta//2):
            if short<=0:continue
            for st in range(max(0,first-4),first+5):
                for swap in (0,1):
                    msg='';pos=st
                    for i in range(N):
                        l=short+delta*((i+swap)%2)
                        seg=main[pos:pos+l];pos+=l
                        if len(seg)!=l:break
                        s=book.get(tone(seg))
                        if s is None or (i<len(d['sync']) and s!=d['sync'][i]):break
                        msg+=s
                    else:
                        raw=msg[len(d['sync']):-7];crc=0
                        for s in msg[-7:]:crc=crc*32+d['alphabet'].index(s)
                        if zlib.crc32(raw.encode())==crc:
                            return raw+'|'+','.join(f'{inv[s][0]}/{inv[s][1]}' for s in d['alphabet'])
    raise ValueError('spectrum card')
def constellation(c):
    import numpy as np
    from itertools import permutations
    from scipy.spatial import cKDTree
    cat,d=[o['json'] for o in c['observations']]
    ids=[r[0] for r in cat['stars']];z=np.array([complex(x,y) for _,x,y in cat['stars']]); candidates=np.array([ids.index(x) for x in d['possible_fiducial_ids']])
    f=np.array([complex(x,y) for x,y in d['fiducials']]);obs=np.array(d['detected_stars']);tree=cKDTree(obs)
    i,j=np.unravel_index(np.argmax(abs(f[:,None]-f[None,:])),(len(f),len(f)))
    for refl in (False,True):
        zz=z.conj() if refl else z;cz=zz[candidates]
        for a,b in permutations(range(len(cz)),2):
            k=(f[j]-f[i])/(cz[b]-cz[a]);scale=abs(k)
            if not d['scale_bounds'][0]<=scale<=d['scale_bounds'][1]:continue
            t=f[i]-k*cz[a];distance=abs(f[:,None]-(cz*k+t)[None,:]);match=np.argmin(distance,axis=1)
            if len(set(match))!=len(f) or max(distance[np.arange(len(f)),match])>8:continue
            zzf=cz[match]
            k,t=np.linalg.lstsq(np.c_[zzf,np.ones(len(f))],f,rcond=None)[0]
            if max(abs(k*zzf+t-f))>d['matching_tolerance']:continue
            fit=zz*k+t;dist,idx=tree.query(np.c_[fit.real,fit.imag])
            good=np.flatnonzero(dist<=d['matching_tolerance'])
            # Refine with matches if some nearby partial matches exist.
            if len(good)>=35:
                target=obs[idx[good],0]+1j*obs[idx[good],1]
                k,t=np.linalg.lstsq(np.c_[np.r_[zzf,zz[good]],np.ones(len(f)+len(good))],np.r_[f,target],rcond=None)[0]
                fit=zz*k+t;dist,idx=tree.query(np.c_[fit.real,fit.imag]);good=np.flatnonzero(dist<=d['matching_tolerance'])
            if len(good)==d['genuine_stars']:
                return ','.join(sorted(ids[g] for g in good))+'|'+','.join(sorted(ids[candidates[g]] for g in match))
    raise ValueError('constellation')
def seating(c):
    d=c['observations'][0]['json'];names=d['names'];cons=d['constraints']
    def ok(r,a,b):
        k=r['kind'];v=r['value']
        if k=='before':return a<b
        if k=='distance':return abs(a-b)==v
        if k=='gap':return abs(a-b)>=v
        if k=='parity':return abs(a-b)%2==v
    def dfs(dom,ass):
        if not dom:return ','.join(sorted(ass,key=ass.get))
        x=min(dom,key=lambda x:len(dom[x]))
        for i in dom[x]:
            new={y:set(s)-{i} for y,s in dom.items() if y!=x}
            for r in cons:
                a,b=r['a'],r['b']
                if a==x and b in new:new[b]={j for j in new[b] if ok(r,i,j)}
                if b==x and a in new:new[a]={j for j in new[a] if ok(r,j,i)}
            if all(new.values()):
                ans=dfs(new,{**ass,x:i})
                if ans:return ans
    ans=dfs({x:set(range(len(names))) for x in names},{});assert ans
    return ans
def mutual(c):
    from itertools import permutations
    d=c['observations'][0]['json'];L,R,C=d['left_preferences'],d['right_preferences'],d['costs'];n=len(L)
    lr=[[row.index(j) for j in range(n)] for row in L];rr=[[row.index(j) for j in range(n)] for row in R];best=(10**9,())
    for perm in permutations(range(n)):
        cost=sum(C[i][j] for i,j in enumerate(perm))
        if cost>best[0]:continue
        inv=[0]*n
        for i,j in enumerate(perm):inv[j]=i
        if any(rr[j][i]<rr[j][inv[j]] for i in range(n) for j in L[i][:lr[i][perm[i]]]):continue
        best=min(best,(cost,perm))
    return str(best[0])+'|'+','.join(map(str,best[1]))
def echoes(c):
    import struct
    obs=c['observations'];card=obs[0]['json'];blocks=defaultdict(set)
    for o in obs[1:]:
        raw=base64.b64decode(o['base64'])
        if len(raw)<8:continue
        for rev in (0,1):
            if rev==0:parent,ordinal,n,crc=struct.unpack('<BBHI',raw[:8])
            else:crc,ordinal,parent,n=struct.unpack('>IBBH',raw[:8])
            if n!=len(raw)-8 or n%2 or ordinal>=8:continue
            key=(parent^ordinal*29)&255;data=bytes(b^key for b in raw[8:])
            out=bytearray();last=0;valid=True
            for a,b in zip(data[::2],data[1::2]):
                if rev:a,b=b,a
                if not a:valid=False;break
                for _ in range(a):
                    last^=b;out.append(last)
            if valid and zlib.crc32(out)==crc:blocks[ordinal,parent].add((bytes(out),crc))
    @lru_cache(None)
    def live(i,parent):
        if i==card['blocks']:return parent==card['terminal_crc32']
        return any(live(i+1,crc) for data,crc in blocks[i%8,parent&255])
    def dfs(i,parent,raw):
        if i==card['blocks']:
            if parent==card['terminal_crc32'] and hashlib.sha256(raw).hexdigest()==card['archive_sha256']:return raw
            return
        for data,crc in blocks[i%8,parent&255]:
            if live(i+1,crc):
                out=dfs(i+1,crc,raw+data)
                if out:return out
    out=dfs(0,0,b'');assert out
    return out.decode()
def quadratic(c):
    import numpy as np,random
    from itertools import combinations
    d=c['observations'][0]['json'];p=d['p']
    A=np.array([[1]+x+[x[i]*x[j]%p for i,j in combinations(range(7),2)]+[y] for x,y in d['probes']],dtype=np.int64)
    n=A.shape[1]-1;rng=random.Random(100)
    for _ in range(100000):
        M=A[rng.sample(range(len(A)),n)].copy()
        for j in range(n):
            piv=next((i for i in range(j,n) if M[i,j]),None)
            if piv is None:break
            M[[j,piv]]=M[[piv,j]];M[j]=M[j]*pow(int(M[j,j]),-1,p)%p
            v=M[:,j].copy();v[j]=0;M=(M-v[:,None]*M[j])%p
        else:
            x=M[:,-1]
            if np.count_nonzero((A[:,:-1]@x-A[:,-1])%p)==18:
                return ','.join(map(str,x))
    raise ValueError('quadratic')
def perspective(c):
    import numpy as np
    from fractions import Fraction
    from itertools import combinations,product
    d=c['observations'][0]['json'];rows=[]
    for x,y,us,vs in d['control']:
        u,v=float(Fraction(us)),float(Fraction(vs))
        rows.append(([x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y],u*101,v*101))
    for inds in combinations(range(len(rows)),4):
        A=np.array([row for i in inds for row in rows[i][:2]]);B=np.array([rhs for i in inds for rhs in rows[i][2:]])
        try:coef=np.linalg.solve(A,B)
        except np.linalg.LinAlgError:continue
        if max(abs(coef-np.rint(coef)))>1e-5:continue
        a,b,c,e,f,g,h,i=map(int,np.rint(coef))
        def proj(x,y):
            den=h*x+i*y+101
            if not den:return None
            return Fraction(a*x+b*y+c,den),Fraction(e*x+f*y+g,den)
        if sum(proj(x,y)==(Fraction(u),Fraction(v)) for x,y,u,v in d['control'])<len(rows)-5:continue
        for x,y in product(range(1,12),repeat=2):
            if proj(x,y)==tuple(map(Fraction,d['photograph'])):return f'{x},{y}'
    raise ValueError('homography')
def fracture(c):
    d=c['observations'][0]['json'];n=d['vertices'];w=d['diagonal_cost']
    @lru_cache(None)
    def dp(i,j):
        if j-i<=1:return 0,()
        cost=0 if (i,j)==(0,n-1) else w[i][j];edge=() if (i,j)==(0,n-1) else ((i,j),)
        return min((a+b+cost,tuple(sorted(l+r+edge))) for k in range(i+1,j) for a,l in [dp(i,k)] for b,r in [dp(k,j)])
    cost,pairs=dp(0,n-1)
    return str(cost)+'|'+','.join(f'{i}-{j}' for i,j in pairs)
def resonance(c):
    import numpy as np,random
    d,r=[o['json'] for o in c['observations']];A=np.array([x[1:]+[1] for x,y in d['trials']]);Y=np.array([y-x[0] for x,y in d['trials']]);rng=random.Random(42)
    for _ in range(10000):
        ix=rng.sample(range(len(A)),A.shape[1])
        try:k=np.linalg.solve(A[ix],Y[ix])
        except np.linalg.LinAlgError:continue
        coeff=np.rint(k).astype(int)
        if np.count_nonzero(A@coeff!=Y)==d['faults']:break
    else:raise ValueError('kernel')
    kernel=[1]+list(map(int,coeff[:-1]));bias=int(coeff[-1]);samples=r['samples']
    for i in range(len(samples)):
        hist=r['history_oldest_first'][:];msg=[]
        for o in samples[i:]+samples[:i]:
            x=o-bias-sum(k*v for k,v in zip(kernel[1:],hist[-8:][::-1]))
            if not 0<=x<128:break
            hist.append(x);msg.append(x)
        else:
            raw=bytes(msg)
            if zlib.crc32(raw)==r['message_crc32']:return raw.decode('ascii')+'|'+','.join(map(str,kernel+[bias]))
    raise ValueError('ring')
def severance(c):
    from itertools import combinations
    d=c['observations'][0]['json'];n=d['vertices'];k=d['left_size'];qs=[(sum(1<<i for i in q['vertices']),q['left_count']) for q in d['quotas']];best=(10**9,())
    for combo in combinations(range(1,n),k-1):
        mask=1+sum(1<<i for i in combo)
        if any((mask&m).bit_count()!=c for m,c in qs):continue
        cost=sum(w for a,b,w in d['edges'] if ((mask>>a)^(mask>>b))&1)
        best=min(best,(cost,(0,)+combo))
    return str(best[0])+'|'+','.join(map(str,best[1]))
def ghost(c):
    import numpy as np,random
    from collections import Counter
    d,a,b=[o['json'] for o in c['observations']]
    pairs=d['feature_pairs'];per=[]
    for j in range(8):
        per.append(max(range(8),key=lambda i:sum(t['canonical'][i]==t['sensor_b'][j] for t in pairs)))
    q=d['quantum']
    gain,bias=next((g,h) for g in d['gain_options'] for h in range(d['bias_bounds'][0],d['bias_bounds'][1]+1) if sum((g*t['level']+h)//q*q!=t['reading'] for t in d['gain_calibration'])==d['gain_faults'])
    A=np.array([[1]+v['features'] for v in a['rows']]);Y=np.array([v['reading'] for v in a['rows']])
    B=np.c_[np.ones(len(b['rows']),int),np.array([v['features'] for v in b['rows']])[:,np.argsort(per)]];Z=np.array([v['reading'] for v in b['rows']])
    rng=random.Random(42)
    for _ in range(100000):
        idx=rng.sample(range(len(A)),9)
        try:x=np.linalg.solve(A[idx],Y[idx])
        except np.linalg.LinAlgError:continue
        x=np.rint(x).astype(int)
        if np.any(abs(x)>27):continue
        ba=A@x!=Y
        if sum(ba)!=a['bad_count']:continue
        bb=(gain*(B@x)+bias)//q*q!=Z
        if sum(bb)!=b['bad_count']:continue
        bad=[v['id'] for rows,mask in [(a['rows'],ba),(b['rows'],bb)] for v,e in zip(rows,mask) if e]
        return ','.join(map(str,x))+'|'+','.join(map(str,per))+f'|{gain},{bias}|'+','.join(sorted(bad))
    raise ValueError('ghost model')
def sight(c):
    import numpy as np
    from itertools import combinations
    d=c['observations'][0]['json'];rays=d['rays'];P=np.array([r[1] for r in rays]);V=np.array([r[2] for r in rays])
    for i,j in combinations(range(len(rays)),2):
        a,b=np.linalg.lstsq(np.c_[V[i],-V[j]],P[j]-P[i],rcond=None)[0]
        pt=np.rint(P[i]+a*V[i]).astype(int)
        delta=pt-P;good=np.all(np.cross(delta,V)==0,axis=1)&(np.sum(delta*V,axis=1)>=0)
        if sum(good)==18:return ','.join(map(str,pt))+'|'+','.join(sorted(r[0] for r,e in zip(rays,good) if not e))
    raise ValueError('sight')
def bloom(c):
    from collections import Counter
    bridges,d=[o['json'] for o in c['observations']]
    def rc(s):return s.translate(str.maketrans('ACGT','TGCA'))[::-1]
    def canon(s):return min(s,rc(s))
    k=d['k'];N=d['length'];anchor=d['anchor']
    count=Counter(canon(s) for s in d['reads'])
    counts={s:round(n/d['nominal_depth']) for s,n in count.items() if round(n/d['nominal_depth'])>0}
    adj=defaultdict(list)
    for s in counts:
        for t in {s,rc(s)}:adj[t[:-1]].append(t)
    # The paired reads require that at least one of the two orientations occurs.
    pairs=[(p['left'],p['right'],p['start_distance']) for p in bridges['bridges']]
    oriented=defaultdict(list)
    for i,(a,b,dist) in enumerate(pairs):
        oriented[a].append((i,b,dist));oriented[rc(b)].append((i,rc(a),dist))
    assert sum(counts.values())==N
    counts[canon(anchor)]-=1
    # path of kmers; validate each full circular candidate against paired reads.
    path=[anchor];sys.setrecursionlimit(10000)
    def dfs():
        if len(path)==N:
            if path[-1][1:]!=anchor[:-1]:return
            seq=anchor+''.join(t[-1] for t in path[1:]);seq=seq[:N];loop=seq+seq[:max(dist for _,_,dist in pairs)+k]
            if all(any(loop[i:i+k]==a and loop[i+dist:i+dist+k]==b or loop[i:i+k]==rc(b) and loop[i+dist:i+dist+k]==rc(a) for i in range(N)) for a,b,dist in pairs):return seq
            return
        for t in adj[path[-1][1:]]:
            ca=canon(t)
            if counts[ca]==0:continue
            # A unique paired end (in either orientation) already seen in correct orientation must match.
            p=len(path)
            # If earlier left read occurs exactly once, the paired right is forced.
            forced=False
            for dist in {v[2] for v in pairs}:
                if p>=dist:
                    old=path[p-dist]
                    for _,r,dd in oriented[old]:
                        if dd==dist and t!=r:forced=True
            if forced:continue
            counts[ca]-=1;path.append(t)
            out=dfs()
            if out:return out
            path.pop();counts[ca]+=1
    out=dfs();assert out
    return out
def feedback(c):
    from collections import Counter
    d=c['observations'][0]['json']; p=251;probes=d['probes'];target=d['target']
    aopts=[]
    for a in range(p):
        same=0
        for i in range(1,len(probes[0][0])):
            vals=[(y[i]-x[i]-a*y[i-1])%p for x,y in probes]
            same+=Counter(vals).most_common(1)[0][1]
        aopts.append((same,a))
    a=max(aopts)[1]
    for period in range(5,11):
        groups=[[] for _ in range(period)]
        for x,y in probes:
            for i in range(1,len(x)):groups[i%period].append((y[i]-x[i]-a*y[i-1])%p)
        key=[Counter(g).most_common(1)[0][0] for g in groups]
        if sum(v!=k for g,k in zip(groups,key) for v in g)>2:continue
        initial=Counter((y[0]-x[0])%p for x,y in probes).most_common(1)[0][0]
        raw=bytes([(target[0]-initial)%p]+[(target[i]-key[i%period]-a*target[i-1])%p for i in range(1,len(target))])
        if hashlib.sha256(raw).hexdigest()==d['answer_sha256']:return raw.decode('ascii')
    raise ValueError('feedback')
def maze(c):
    import heapq
    d=c['observations'][0]['json'];grid=d['rows'];start=next((r,row.index('S')) for r,row in enumerate(grid) if 'S' in row)
    state=(*start,0,0,0,0); heap=[(0,'',state)];seen={state:(0,'')}
    while heap:
        t,path,s=heapq.heappop(heap)
        if seen[s]!=(t,path):continue
        r,col,keys,doors,bits,mod=s
        if grid[r][col]=='X':return f'{t}|{path}'
        for move,dr,dc in [('D',1,0),('L',0,-1),('R',0,1),('U',-1,0),('W',0,0)]:
            rr,cc=r+dr,col+dc;tile=grid[rr][cc];nt=t+(3 if tile=='~' and move!='W' else 1)
            if tile=='#' or nt>d['time_limit']:continue
            nk,nd,nb=keys,doors,bits
            if move!='W':
                if tile in 'abc':nk|=1<<'abc'.index(tile)
                if tile in 'ABC':
                    bit=1<<'ABC'.index(tile)
                    if not nk&bit:continue
                    nd|=bit
                if tile in '1234':nb^=1<<'1234'.index(tile)
                if tile=='!' and nb!=15 or tile=='%' and nb&5!=5 or tile=='?' and nt%5 not in (0,1):continue
                if tile=='X' and (nk,nd,nb)!=(7,7,15):continue
            ns=(rr,cc,nk,nd,nb,nt%5);v=(nt,path+move)
            if ns not in seen or v<seen[ns]:seen[ns]=v;heapq.heappush(heap,(*v,ns))
    raise ValueError('maze')
def ivory(c):
    from itertools import product
    from functools import reduce
    from operator import or_,and_
    d=c['observations'][0]['json'];n=d['size'];ALL=(1<<n)-1
    def gen(clue):
        runs=clue['runs'];total=clue['total'];missing=runs.count(None);remain=total-sum(x or 0 for x in runs)
        opts=[()] if not missing else [x for x in product(range(1,remain+1),repeat=missing) if sum(x)==remain]
        out=[]
        for repl in opts:
            it=iter(repl);rr=[next(it) if x is None else x for x in runs]
            def place(i,start,mask):
                if i==len(rr):out.append(mask);return
                for j in range(start,n-sum(rr[i:])-(len(rr)-i-1)+1):
                    place(i+1,j+rr[i]+1,mask|((1<<rr[i])-1)<<j)
            place(0,0,0)
        return out
    domains=[gen(x) for x in d['rows']+d['columns']]
    def dfs(dom):
        while True:
            if any(not s for s in dom):return
            masks=[(reduce(and_,s),reduce(or_,s)) for s in dom]
            new=[];change=False
            for i,s in enumerate(dom):
                req=allowed=0
                for j in range(n):
                    a,b=masks[n+j if i<n else j];bit=i if i<n else i-n
                    req|=((a>>bit)&1)<<j;allowed|=((b>>bit)&1)<<j
                ss=[v for v in s if v&req==req and v&~allowed==0]
                change|=len(ss)!=len(s);new.append(ss)
            dom=new
            if not change:break
        if any(not s for s in dom):return
        if all(len(x)==1 for x in dom):
            board=[[dom[i][0]>>j&1 for j in range(n)] for i in range(n)]
            q=[sum(board[i][j] for i in range(r,r+n//2) for j in range(k,k+n//2)) for r in (0,n//2) for k in (0,n//2)]
            dia=[sum(board[i][i] for i in range(n)),sum(board[i][n-1-i] for i in range(n))]
            if q!=d['quadrants'] or dia!=d['diagonals']:return
            return ''.join(str(v) for row in board for v in row)
        i=min((i for i,s in enumerate(dom) if len(s)>1),key=lambda i:len(dom[i]))
        for v in dom[i]:
            new=dom.copy();new[i]=[v];ans=dfs(new)
            if ans:return ans
    ans=dfs(domains);assert ans
    return ans
def stripes(c):
    from functools import reduce
    from operator import xor
    obs=c['observations'];d=obs[0]['json'];lanes=defaultdict(dict)
    for o in obs[1:]:
        b=base64.b64decode(o['base64'])
        if zlib.crc32(b[:-4])!=int.from_bytes(b[-4:],'big'):continue
        lanes[int.from_bytes(b[:2],'big')][b[2]]=b[3:-4]
    out=b'';n=d['data_lanes']
    for i,l in sorted(lanes.items()):
        missing=set(range(n+1))-set(l);assert len(missing)==1
        x=missing.pop()
        if x<n:l[x]=bytes(reduce(xor,vs) for vs in zip(*l.values()))
        out+=b''.join(l[j] for j in range(n))
    out=out[:d['size']];assert hashlib.sha256(out).hexdigest()==d['archive_sha256']
    return out[256:304].decode('ascii')
def projective(c):
    from itertools import combinations
    d=c['observations'][0]['json'];p=d['p']
    def row(x,y):
        u,v=(1,0) if x==p else (x,1)
        a,b=(1,0) if y==p else (y,1)
        return [b*u,b*v,-a*u,-a*v]
    for subset in combinations(d['probes'][:12],3):
        for fix in range(4):
            rows=[[r[i] for i in range(4) if i!=fix]+[-r[fix]] for r in [row(*s) for s in subset]]
            try:coef=modsolve(rows,p)
            except AssertionError:continue
            coef.insert(fix,1);a,b,c,e=coef
            if (a*e-b*c)%p==0:continue
            def f(x):
                u,v=(1,0) if x==p else (x,1)
                den=(c*u+e*v)%p
                return (a*u+b*v)*pow(den,-1,p)%p if den else p
            if sum(f(x)!=y for x,y in d['probes'])==9:
                inv={f(x):x for x in range(p+1)}
                return bytes(inv[y] for y in d['target']).decode('ascii')
    raise ValueError('projective')
def cages(c):
    from itertools import product
    d=c['observations'][0]['json'];n=d['size']; giv=dict(d['givens'])
    cages=[g['cells'] for g in d['cages']]
    opts=[]
    for g in d['cages']:
        cells=g['cells'];r=[]
        for v in product(*(range(1,n+1) if i not in giv else [giv[i]] for i in cells)):
            if sum(v)!=g['sum']:continue
            if any(v[a]==v[b] and (cells[a]//n==cells[b]//n or cells[a]%n==cells[b]%n) for a in range(len(v)) for b in range(a)):continue
            r.append(v)
        opts.append(r)
    lines=[[r*n+j for j in range(n)] for r in range(n)]+[[r*n+j for r in range(n)] for j in range(n)]
    def dfs(dom):
        while True:
            if any(not z for z in dom):return
            allowed=[set() for _ in range(n*n)]
            for cells,values in zip(cages,dom):
                for i,v in zip(cells,zip(*values)):allowed[i]=set(v)
            for line in lines:
                singles=[next(iter(allowed[i])) for i in line if len(allowed[i])==1]
                if len(singles)!=len(set(singles)):return
                for i in line:
                    if len(allowed[i])>1:allowed[i]-=set(singles)
                for k in range(1,n+1):
                    loc=[i for i in line if k in allowed[i]]
                    if not loc:return
                    if len(loc)==1:allowed[loc[0]]={k}
            new=[[v for v in values if all(x in allowed[i] for i,x in zip(cells,v))] for cells,values in zip(cages,dom)]
            if all(len(a)==len(b) for a,b in zip(new,dom)):break
            dom=new
        if all(len(v)==1 for v in dom):
            grid=[0]*(n*n)
            for cells,v in zip(cages,dom):
                for i,x in zip(cells,v[0]):grid[i]=x
            return ''.join(map(str,grid))
        j=min((j for j,v in enumerate(dom) if len(v)>1),key=lambda j:len(dom[j]))
        for v in dom[j]:
            new=dom.copy();new[j]=[v];ans=dfs(new)
            if ans:return ans
    ans=dfs(opts);assert ans
    return ans
def lane(c):
    from collections import Counter
    obs=c['observations'];d=obs[0]['json'];n=d['width'];cal=[(bytes.fromhex(a),bytes.fromhex(b)) for a,b in d['calibration']]
    perm=[]
    for j in range(n):
        opts=[]
        for i in range(n):
            k,cnt=Counter(a[i]^b[j] for a,b in cal).most_common(1)[0];opts.append((cnt,i,k))
        _,i,k=max(opts);perm.append((i,k))
    lanes={int(Path(o['name']).stem):base64.b64decode(o['base64']) for o in obs[1:]}
    out=bytearray()
    for row in zip(*(lanes[i] for i in range(n))):
        word=bytearray(n)
        for j,(i,k) in enumerate(perm):word[i]=row[j]^k
        out+=word
    raw=out[:d['size']];assert hashlib.sha256(raw).hexdigest()==d['archive_sha256']
    return raw[256:304].decode('ascii')
def feedback_cell(c):
    d=c['observations'][0]['json'];p=d['p'];a,b=modsolve(d['probes'],p);x=d['terminal']
    for v in reversed(d['inputs']):x=(x-b*v)*pow(a,-1,p)%p
    return str(x)
def serpentine(c):
    d=c['observations'][0]['json'];grid=[]
    for y,row,k in sorted(d['rows']):
        grid.extend(x^(k^17) for x in (row[::-1] if y%2 else row))
    return ''.join(d['alphabet'][grid[i]] for i in d['indices'])
def interaction(c):
    import numpy as np,random
    from itertools import combinations
    d=c['observations'][0]['json'];X=np.array([r['features'] for r in d['rows']]);Y=np.array([r['output'] for r in d['rows']]);rng=random.Random(13)
    for i,j in combinations(range(d['features']),2):
        A=np.c_[np.ones(len(X),int),X,X[:,i]*X[:,j]]
        for _ in range(1500):
            idx=rng.sample(range(len(A)),A.shape[1])
            try:coef=np.linalg.solve(A[idx],Y[idx])
            except np.linalg.LinAlgError:continue
            coef=np.rint(coef).astype(int)
            if np.any(abs(coef)>d['bound']) or not coef[-1]:continue
            bad=A@coef!=Y
            if sum(bad)==d['corrupt_rows']:
                return f'{i},{j}|'+','.join(map(str,coef))+'|'+','.join(sorted(r['id'] for r,x in zip(d['rows'],bad) if x))
    raise ValueError('interaction')
def congruence(c):
    from itertools import combinations
    d=c['observations'][0]['json'];x=[0]*5;m=1
    for table in d['tables']:
        p=table['p'];rows=table['rows']
        for subset in combinations(rows,5):
            try:v=modsolve(subset,p)
            except AssertionError:continue
            if sum(sum(a*b for a,b in zip(r,v))%p!=r[-1] for r in rows)==3:break
        else:raise ValueError('congruence')
        x=[a+m*((b-a)*pow(m,-1,p)%p) for a,b in zip(x,v)];m*=p
    return ','.join(map(str,x))
def meridian(c):
    import numpy as np
    from itertools import permutations,product,combinations
    from collections import Counter
    d,r=[o['json'] for o in c['observations']];models={};bad=[]
    for f in sorted({t['frame'] for t in d['ties']}):
        rec=[t for t in d['ties'] if t['frame']==f];A=np.array([t['local'] for t in rec]);B=np.array([t['global'] for t in rec])
        for perm,sign,scale in product(permutations(range(2)),product((-1,1),repeat=2),d['scales']):
            v=A[:,perm]*np.array(sign)*scale;offset,count=Counter(map(tuple,B-v)).most_common(1)[0]
            if count==d['valid_per_frame']:
                models[f]=(perm,np.array(sign)*scale,np.array(offset))
                bad.extend(t['id'] for t,e in zip(rec,np.any(v+offset!=B,axis=1)) if e);break
        else:raise ValueError('datum')
    def trans(t):
        perm,sgn,off=models[t['frame']]
        return np.array(t['local'])[list(perm)]*sgn+off
    A=np.array([trans(t) for t in r['stations']]);R=np.array([t['square_range'] for t in r['stations']]);D=np.sum(A*A,axis=1)-R
    for i,j,k in combinations(range(len(A)),3):
        try:pt=np.rint(np.linalg.solve(2*(A[[j,k]]-A[i]),D[[j,k]]-D[i])).astype(int)
        except np.linalg.LinAlgError:continue
        if np.any(abs(pt)>2048):continue
        errs=np.sum((A-pt)**2,axis=1)!=R
        if sum(~errs)==19:return ','.join(map(str,pt))+'|'+','.join(sorted(bad))+'|'+','.join(sorted(t['id'] for t,e in zip(r['stations'],errs) if e))
    raise ValueError('beacon')
def blackout(c):
    d,net=[o['json'] for o in c['observations']];schedules={}
    for gate in d['gates']:
        tag=gate['gate'];f=gate['faults']
        opts=[(p,a,s) for p in range(d['period_range'][0],d['period_range'][1]+1) for a in range(p) for s in range(1,p) if sum(((t-a)%p<s)!=v for t,v in gate['observations'])==f]
        assert len(opts)==1;schedules[tag]=opts[0]
    net['edges']=[row[:-1]+list(schedules[row[-1]]) for row in net['edges']]
    return ';'.join(tag+':'+','.join(map(str,schedules[tag])) for tag in sorted(schedules))+'|'+transit({'observations':[{'json':net}]})
def threefold(c):
    import numpy as np
    from scipy.optimize import milp,Bounds,LinearConstraint
    d=c['observations'][0]['json'];items=sorted(d['items'],key=lambda x:x['id']);n=len(items);A=np.array([i['costs'] for i in items]).T;V=np.array([i['value'] for i in items]);bounds=Bounds(0,1)
    con=LinearConstraint(A,-np.inf,d['budgets'])
    r=milp(-V,integrality=np.ones(n),bounds=bounds,constraints=con,options={'mip_rel_gap':0})
    val=int(V@np.rint(r.x).astype(int))
    # With fixed positive benefit, lexicographic order prefers including the first differing item.
    r=milp(-np.array([2**(n-i-1) for i in range(n)],float),integrality=np.ones(n),bounds=bounds,constraints=[con,LinearConstraint(V,val,val)],options={'mip_rel_gap':0})
    x=np.rint(r.x).astype(int)
    return str(val)+'|'+','.join(i['id'] for i,b in zip(items,x) if b)
def parities(c):
    d=c['observations'][0]['json'];n=d['width']**2;known={int(i):v for i,v in d['known'].items()};missing=[i for i in range(n) if i not in known]
    rows=[]
    for q in d['parities']:
        cells=set(q['cells']);rhs=(q['parity']+sum(known[i] for i in cells if i in known))%2
        rows.append([int(i in cells) for i in missing]+[rhs])
    known.update(zip(missing,modsolve(rows,2)))
    return ''.join(str(known[i]) for i in range(n))
def statebus(c):
    d=c['observations'][0]['json'];inv={(s,y):(x,n) for s,x,y,n in d['probes']};s=0;out=[]
    for y in d['target']:
        x,s=inv[s,y];out.append(str(x))
    return ''.join(out)
def morgue(c):
    from itertools import combinations
    import struct
    obs=c['observations'];d=obs[0]['json'];p=d['field']; n=d['degree']+1;cols=d['value_columns'];groups=defaultdict(list)
    for o in obs[1:]:
        b=base64.b64decode(o['base64']);tag=b[:10];x=b[10];vals=list(struct.unpack('>'+('H'*cols),b[11:]));groups[tag].append((Path(o['name']).stem,x,vals))
    chunks={};bad=[]
    for rows in groups.values():
        for exclude in combinations(range(len(rows)),d['corrupt_per_group']):
            kept=[r for i,r in enumerate(rows) if i not in exclude]
            m=[[pow(x,j,p) for j in range(n)]+[vals[0]] for _,x,vals in kept]
            try:coef=modsolve(m,p)
            except AssertionError:continue
            bad0=[i for i,(_,x,v) in enumerate(rows) if sum(coef[j]*pow(x,j,p) for j in range(n))%p!=v[0]]
            if sorted(bad0)==list(exclude):break
        else:raise ValueError('stripe')
        coeffs=[modsolve([[pow(x,j,p) for j in range(n)]+[v[k]] for _,x,v in kept],p) for k in range(cols)]
        raw=bytes(v for row in zip(*coeffs) for v in row)
        index,length=raw[:2];payload=raw[:2+length]
        assert zlib.crc32(payload)==int.from_bytes(raw[2+length:6+length],'big')
        chunks[index]=payload[2:].decode('ascii');bad.extend(rows[i][0] for i in exclude)
    return ''.join(chunks[i] for i in sorted(chunks))+'|'+','.join(sorted(bad))
def trajectory(c):
    import numpy as np
    d=c['observations'][0]['json'];frames=d['frames'];x0,y0=d['anchored_position'];base=np.array([x0,y0])
    t,u=frames[1]['tick'],frames[2]['tick'];mat=np.array([[t,t*(t-1)//2],[u,u*(u-1)//2]])
    pts=[set(map(tuple,f['points'])) for f in frames]
    for a in pts[1]:
        for b in pts[2]:
            va=np.linalg.solve(mat,np.array([a,b])-base)
            if np.max(abs(va-np.rint(va)))>1e-5:continue
            v,acc=np.rint(va).astype(int)
            out=[]
            for f,ps in zip(frames,pts):
                t=f['tick'];xy=tuple(base+v*t+acc*t*(t-1)//2)
                if xy not in ps:break
                out.append(xy)
            else:return ','.join(map(str,[x0,y0,*v,*acc]))+'|'+ ';'.join(','.join(map(str,xy)) for xy in out)
    raise ValueError('trajectory')
def mirror(c):
    d=c['observations'][0]['json'];v=0;m=1
    for p,s,prod,a,b,q,cube in d['rows']:
        r=next(x for x in range(p) if x*(s-x)%p==prod and (a*x*x+b*x)%p==q and (x**3+3*x+5)%p==cube)
        v+=m*((r-v)*pow(m,-1,p)%p);m*=p
    return str(v)
def relative(c):
    import numpy as np
    from itertools import permutations,product,combinations
    from collections import Counter
    r,d=[o['json'] for o in c['observations']];groups=defaultdict(list)
    for t in d['ties']:groups[t['a'],t['b']].append(t)
    models={'F0':((0,1,2),np.ones(3,int),np.zeros(3,int))}
    def transform(f,xy):
        perm,sgn,off=models[f];return np.asarray(xy)[...,list(perm)]*sgn+off
    while len(models)<len(d['frames']):
        for (a,b),ties in groups.items():
            if (a in models)==(b in models):continue
            known,unknown,ka,kb=(a,b,'a_local','b_local') if a in models else (b,a,'b_local','a_local')
            A=np.array([t[kb] for t in ties]);B=transform(known,[t[ka] for t in ties])
            for perm,sign,scale in product(permutations(range(3)),product((-1,1),repeat=3),d['scales']):
                sgn=np.array(sign)*scale;v=A[:,perm]*sgn;off,count=Counter(map(tuple,B-v)).most_common(1)[0]
                if count==d['genuine_per_pair']:models[unknown]=(perm,sgn,np.array(off));break
            else:raise ValueError('relative frame')
    bad=[t['id'] for t in d['ties'] if np.any(transform(t['a'],t['a_local'])!=transform(t['b'],t['b_local']))]
    A=np.array([transform(t['frame'],t['local']) for t in r['stations']]);R=np.array([t['squared_range'] for t in r['stations']]);D=np.sum(A*A,axis=1)-R
    for i,j,k,l in combinations(range(len(A)),4):
        try:pt=np.rint(np.linalg.solve(2*(A[[j,k,l]]-A[i]),D[[j,k,l]]-D[i])).astype(int)
        except np.linalg.LinAlgError:continue
        errs=np.sum((A-pt)**2,axis=1)!=R
        if sum(~errs)==17:return ','.join(map(str,pt))+'|'+','.join(sorted(bad))+'|'+','.join(sorted(t['id'] for t,e in zip(r['stations'],errs) if e))
    raise ValueError('relative beacon')
def polyform(c):
    from itertools import product
    d=c['observations'][0]['json'];w,h=d['width'],d['height'];grid={(x,y) for x in range(w) for y in range(h)}-set(map(tuple,d['holes']));anchors={id:tuple(xy) for id,xy in d['anchors'].items()};allanchors=set(anchors.values())
    dom={}
    for id,cells in d['pieces'].items():
        variants=set()
        for swap,sx,sy in product((0,1),(-1,1),(-1,1)):
            a=[((y if swap else x)*sx,(x if swap else y)*sy) for x,y in cells]
            for ax,ay in a:
                ox,oy=anchors[id][0]-ax,anchors[id][1]-ay
                v=frozenset((x+ox,y+oy) for x,y in a)
                if v<=grid and v&allanchors=={anchors[id]}:variants.add(v)
        dom[id]=list(variants)
    def dfs(dom,assigned):
        if not dom:return assigned
        i=min(dom,key=lambda k:len(dom[k]))
        for v in dom[i]:
            new={j:[u for u in opts if not u&v] for j,opts in dom.items() if j!=i}
            if all(new.values()):
                out=dfs(new,{**assigned,i:v})
                if out:return out
    out=dfs(dom,{});assert out
    return '|'.join(i+':'+','.join(f'{x}.{y}' for x,y in sorted(out[i],key=lambda xy:(xy[1],xy[0]))) for i in sorted(out))
def fractional(c):
    from fractions import Fraction
    d=c['observations'][0]['json'];x=Fraction(int(d['tag_hex'],16),2**d['denominator_power']);w=d['weights'];total=sum(w);s=''
    for _ in range(d['length']):
        v=x*total
        for symbol,weight in zip(d['alphabet'],w):
            if v<weight:s+=symbol;x=v/weight;break
            v-=weight
    assert zlib.crc32(s.encode())==d['crc32']
    return s
def roots(c):
    import numpy as np
    d=c['observations'][0]['json'];p=d['p'];x=np.arange(p,dtype=np.int64);v=np.zeros_like(x)
    for a in reversed(d['coefficients']):v=(v*x+a)%p
    return ','.join(map(str,np.flatnonzero(v==0)))
def exponent(c):
    d=c['observations'][0]['json'];p=d['p'];g=d['calibration'][0][0];log={};v=1
    for i in range(p-1):log[v]=i;v=v*g%p
    e=[log[y] for _,y in d['calibration']]
    return bytes(pow(y,pow(e[i%len(e)],-1,p-1),p) for i,y in enumerate(d['target'])).decode('ascii')
def drift(c):
    from collections import Counter
    d=c['observations'][0]['json'];clocks={}
    for dev in sorted({r['device'] for r in d['calibration']}):
        rows=[r for r in d['calibration'] if r['device']==dev]
        for g in d['gain_options']:
            for p in range(d['step_period_bounds'][0],d['step_period_bounds'][1]+1):
                b,cnt=Counter(r['raw']-g*r['reference']-r['reference']//p for r in rows).most_common(1)[0]
                if cnt==len(rows)-d['bad_per_device']:clocks[dev]=(g,b,p)
    events=[]
    for r in d['events']:
        g,b,p=clocks[r['device']];y=r['raw'];t=(y-b)*p//(g*p+1)
        t=next(t+i for i in range(-2,3) if g*(t+i)+b+(t+i)//p==y)
        events.append((t,r['id']))
    return ','.join(id for t,id in sorted(events))+'|'+ ';'.join(dev+':'+','.join(map(str,v)) for dev,v in sorted(clocks.items()))
def splitcode(c):
    from itertools import combinations
    d=c['observations'][0]['json'];p=d['p'];rows=[[pow(x,i,p) for i in range(9)]+[(y-pow(x,9,p))%p] for x,y in d['observations']]
    import random
    rng=random.Random(42)
    for _ in range(10000):
        sub=rng.sample(rows,9)
        try:a=modsolve(sub,p)
        except AssertionError:continue
        if sum(sum(v*k for v,k in zip(row,a))%p!=row[-1] for row in rows)!=5:continue
        roots=[x for x in range(p) if (pow(x,9,p)+sum(v*pow(x,i,p) for i,v in enumerate(a)))%p==0]
        if len(roots)==9:return ','.join(map(str,roots))
    raise ValueError('split code')
def dendrite(c):
    from collections import Counter
    d=c['observations'][0]['json'];pairs=defaultdict(list)
    for a,b,v in d['replicates']:pairs[tuple(sorted((a,b)))].append(v)
    edges=sorted((Counter(v).most_common(1)[0][0],a,b) for (a,b),v in pairs.items())
    cluster={x:{x} for x in d['leaves']};out=[]
    for height,a,b in edges:
        if cluster[a]==cluster[b]:continue
        v=cluster[a]|cluster[b]
        for x in v:cluster[x]=v
        out.append(str(height)+':'+','.join(sorted(v)))
    return ';'.join(out)
def scans(c):
    import numpy as np
    from itertools import permutations,product
    from collections import Counter
    d=c['observations'][0]['json'];G=np.array(d['global']);out=[]
    for s in sorted(d['scans'],key=lambda s:s['id']):
        A=np.array(s['points'])
        for perm,sgn in product(permutations(range(3)),product((-1,1),repeat=3)):
            z=A[:,perm]*sgn
            off,cnt=Counter(map(tuple,(G[:,None,:]-z[None,:,:]).reshape(-1,3))).most_common(1)[0]
            if cnt==21:
                out.append(s['id']+':'+','.join(map(str,perm+sgn+off)));break
        else:raise ValueError('scan')
    return ';'.join(out)
def scarred(c):
    d=c['observations'][0]['json'];n=d['original_length'];alphabet=d['alphabet'];out=[]
    for r in sorted(d['records'],key=lambda r:r['index']):
        v=next((s for s in r['copies'] if len(s)==n+1),r['copies'][0])
        if len(v)>n:bases=(v[:i]+v[i+1:] for i in range(len(v)))
        else:bases=(v[:i]+a+v[i:] for i in range(len(v)+1) for a in alphabet)
        found=None
        for s in bases:
            for i in range(n):
                for a in alphabet:
                    t=s[:i]+a+s[i+1:]
                    if zlib.crc32(t.encode())==r['crc32']:found=t;break
                if found:break
            if found:break
        assert found;out.append(found)
    return ''.join(out)
def trellis(c):
    obs={o['name']:o['json'] for o in c['observations']};d=obs['known-experiments.json'];r=obs['capture.json']
    xs=[];ys=[]
    for e in d['training']:
        h=0
        for i,b in enumerate(e['input']):
            x=(h<<1)|int(b);h=x&15;xs.append(x);ys.append(e['output'][3*i:3*i+3])
    mask=[];pol=[]
    for j in range(3):
        _,m,k=min((sum((((x&m).bit_count()%2)^k)!=int(y[j]) for x,y in zip(xs,ys)),m,k) for m in range(1,32) for k in (0,1))
        mask.append(m);pol.append(k)
    dp={0:(0,'')};s=r['encoded']
    for i in range(0,len(s),3):
        y=s[i:i+3];new={}
        for h,(dist,path) in dp.items():
            for b in (0,1):
                x=(h<<1)|b;k=x&15
                v=(dist+sum((((x&m).bit_count()%2)^p)!=int(z) for m,p,z in zip(mask,pol,y)),path+str(b))
                if k not in new or v<new[k]:new[k]=v
        dp=new
    bits=dp[0][1][:-4];raw=bytes(int(bits[i:i+8],2) for i in range(0,len(bits),8))
    assert zlib.crc32(raw[:-4])==int.from_bytes(raw[-4:],'big')
    return raw[:-4].decode('ascii')+'|'+','.join(map(str,mask))+'|'+''.join(map(str,pol))
def circular(c):
    d=c['observations'][0]['json'];p=d['p'];n=17
    rows=[[y[(i-j)%n] for j in range(n)]+[x[i]] for x,y in d['probes'] for i in range(n)]
    key=modsolve(rows,p)
    out=bytes(sum(key[j]*y[(i-j)%n] for j in range(n))%p for y in d['target'] for i in range(n))
    return out.rstrip(b'\0').decode('ascii')
def drifted(c):
    import numpy as np
    from itertools import combinations
    from math import isqrt
    d=c['observations'][0]['json'];groups=defaultdict(list);coef={}
    for k,x,y in d['tie_points']:groups[k].append((x,y))
    for k,rows in groups.items():
        best=(-1,())
        for triple in combinations(rows,3):
            A=np.array([[x*x,x,1] for x,y in triple]);Y=np.array([y for x,y in triple])
            try:v=np.linalg.solve(A,Y)
            except np.linalg.LinAlgError:continue
            a,b,c=map(int,np.rint(v))
            if a<=0:continue
            cnt=sum(a*x*x+b*x+c==y for x,y in rows)
            if cnt>best[0]:best=cnt,(a,b,c)
        coef[k]=best[1]
    out=[]
    for k,y in d['targets']:
        a,b,c=coef[k];s=isqrt(b*b-4*a*(c-y));x=(-b+s)//(2*a);assert a*x*x+b*x+c==y;out.append(x)
    return ','.join(map(str,out))
def composite(c):
    import random
    d=c['observations'][0]['json'];p=d['p'];n=len(d['probes'][0][0]);rng=random.Random(42);coefs=[]
    for j in range(n):
        rows=[x+[1,y[j]] for x,y in d['probes']]
        best=(0,[])
        for _ in range(200):
            try:v=modsolve(rng.sample(rows,n+1),p)
            except AssertionError:continue
            cnt=sum(sum(a*b for a,b in zip(r,v))%p==r[-1] for r in rows)
            if cnt>best[0]:best=(cnt,v)
            if cnt==len(rows):break
        coefs.append(best[1])
    raw=b''
    for y in d['target']:
        raw+=bytes(modsolve([r[:-1]+[(v-r[-1])%p] for r,v in zip(coefs,y)],p))
    return raw.rstrip(b'\0').decode('ascii')
def triangular(c):
    from itertools import combinations
    d=c['observations'][0]['json'];n=d['width'];probes=d['probes'];m=len(probes)
    cols=[sum(((x>>i)&1)<<j for j,(x,y) in enumerate(probes)) for i in range(n)];mods=[]
    for i in range(n):
        basis={}
        def reduce(v):
            comb=0
            for bit,(x,k) in sorted(basis.items(),reverse=True):
                if v>>bit&1:v^=x;comb^=k
            return v,comb
        for j,v in enumerate([(1<<m)-1]+cols[:i]):
            r,k=reduce(v)
            if r:basis[r.bit_length()-1]=(r,k^(1<<j))
        target=sum((((x^y)>>i)&1)<<j for j,(x,y) in enumerate(probes))
        for pair in combinations(range(i),2) if i>=2 else [None]:
            v=target if pair is None else target^(cols[pair[0]]&cols[pair[1]])
            remainder,k=reduce(v)
            if not remainder:mods.append((k,pair));break
        else:raise ValueError('triangular')
    vals=[]
    for y in d['target']:
        x=0
        for i,(k,pair) in enumerate(mods):
            b=(y>>i&1)^(k&1)^((x&(k>>1)).bit_count()&1)
            if pair:b^=(x>>pair[0]&1)&(x>>pair[1]&1)
            x|=b<<i
        vals.append(x)
    for endian in ('little','big'):
        raw=b''.join(x.to_bytes(n//8,endian) for x in vals).rstrip(b'\0')
        if hashlib.sha256(raw).hexdigest()==d['answer_sha256']:return raw.decode('ascii')
    raise ValueError('triangular bytes')
def serial(c):
    d=c['observations'][0]['json'];p=d['p'];rows=defaultdict(list)
    for k,x,y in d['probes']:rows[k].append([x,1,y])
    coefs={k:modsolve(r,p) for k,r in rows.items()};x=d['terminal']
    for k in reversed(d['program']):
        a,b=coefs[k];x=(x-b)*pow(a,-1,p)%p
    return str(x)
def anisotropic(c):
    import numpy as np
    from collections import Counter
    from itertools import product
    d=c['observations'][0]['json'];A=np.array([r[1:] for r in d['base']]);B=np.array(d['unlabelled']);pts=set(map(tuple,B))
    for perm,sx,sy in product(((0,1),(1,0)),range(2,7),range(2,7)):
        x=A[:,perm]*[sx,sy];off,cnt=Counter(map(tuple,(B[:,None,:]-x[None,:,:]).reshape(-1,2))).most_common(1)[0]
        if cnt==23:return ','.join(sorted(r[0] for r,v in zip(d['base'],x+off) if tuple(v) in pts))
    raise ValueError('survey')
def coupled(c):
    d=c['observations'][0]['json'];P=d['placement'];I=d['interaction'];D=d['distance'];n=len(P);best=(10**9,());ass=[-1]*n
    domain={i:[j for j,v in enumerate(P[i]) if v is not None] for i in range(n)}
    def dfs(dom,cost):
        nonlocal best
        if not dom:best=min(best,(cost,tuple(ass)));return
        approx={i:[(P[i][j]+sum(I[i][k]*D[j][s] for k,s in enumerate(ass) if s>=0),j) for j in v] for i,v in dom.items()}
        if cost+sum(min(v)[0] for v in approx.values())>best[0]:return
        i=min(dom,key=lambda i:len(dom[i]))
        for add,j in sorted(approx[i]):
            new={k:[s for s in v if s!=j] for k,v in dom.items() if k!=i}
            if all(new.values()):
                ass[i]=j;dfs(new,cost+add);ass[i]=-1
    dfs(domain,0)
    return ','.join(map(str,best[1]))+'|'+str(best[0])
def subset(c):
    d=c['observations'][0]['json'];w=d['weights'];n=len(w);k=n//2
    def gen(lo,hi):
        states=[(0,0,0,0)]
        for i in range(lo,hi):
            states+= [(a+w[i],b+(i+1)**3,c+1,m|1<<i) for a,b,c,m in states]
        return states
    lookup={(a,b,c):m for a,b,c,m in gen(0,k)}
    for a,b,c,m in gen(k,n):
        v=lookup.get((d['sum']-a,d['check']-b,15-c))
        if v is not None:return ','.join(str(i) for i in range(n) if (m|v)>>i&1)
    raise ValueError('subset')
def latent(c):
    d=c['observations'][0]['json'];S=d['states'];T=d['transition_cost'];E=d['emission_cost'];dp={d['start']:(0,'')}
    for o in d['observations']:
        dp={j:min((cost+T[i][j]+E[j][o],path+S[j]) for i,(cost,path) in dp.items()) for j in range(len(S))}
    cost,path=dp[d['terminal']];return f'{cost}|{path}'
def overlap(c):
    d=c['observations'][0]['json'];cells={}
    for st,k,v in d['records']:
        for j,x in enumerate(v):
            i=(st+(j+k)%16)%101
            assert i not in cells or cells[i]==x;cells[i]=x
    return ','.join(str(cells[i]) for i in d['indices'])
def itinerary(c):
    d=c['observations'][0]['json'];costs=d['costs'];n=len(costs);full=(1<<n)-1;pred=[0]*n
    for a,b in d['precedence']:pred[b]|=1<<a
    @lru_cache(None)
    def dp(mask,i):
        if mask==full:return (0,()) if i==n-1 else (10**9,())
        opts=[]
        for j,v in enumerate(costs[i]):
            if v is None or mask>>j&1 or pred[j]&mask!=pred[j] or (j==n-1 and mask|1<<j!=full):continue
            a,p=dp(mask|1<<j,j);opts.append((a+v,(j,)+p))
        return min(opts,default=(10**9,()))
    cost,path=dp(1,0);return str(cost)+'|'+','.join(map(str,(0,)+path))
def dispatch_rig(c):
    from itertools import permutations
    d=c['observations'][0]['json'];J=d['jobs'];C=d['crews'];F=d['fees'];T=d['initial_travel'];opts=[]
    for i,crew in enumerate(C):
        row=[]
        for a,b in permutations(range(len(J)),2):
            if F[i][a] is None or F[i][b] is None:continue
            p,q=J[a],J[b]
            s=max(p['earliest'],crew['ready']+T[i][a]);e=s+p['duration']
            t=max(q['earliest'],e+d['transfer_time'][a][b]);u=t+q['duration']
            if e>p['latest_finish'] or u>q['latest_finish']:continue
            rig=(sum(1<<k for k in range(s,e)) if p['equipment'] else 0)|(sum(1<<k for k in range(t,u)) if q['equipment'] else 0)
            cost=F[i][a]+F[i][b]+d['transfer_fee'][a][b]+T[i][a]*d['travel_charge']
            row.append((cost,(a,b),1<<a|1<<b,rig))
        opts.append(sorted(row))
    best=(10**12,());ass=[None]*len(C)
    def dfs(todo,used,rig,cost):
        nonlocal best
        if not todo:best=min(best,(cost,tuple(ass)));return
        avail={i:[v for v in opts[i] if not v[2]&used and not v[3]&rig] for i in todo}
        if any(not v for v in avail.values()) or cost+sum(v[0][0] for v in avail.values())>best[0]:return
        i=min(todo,key=lambda i:len(avail[i]))
        for w,pair,mask,r in avail[i]:
            ass[i]=pair;dfs(todo-{i},used|mask,rig|r,cost+w)
    dfs(set(range(len(C))),0,0,0)
    return '|'.join(f'{crew["id"]}:{J[a]["id"]}>{J[b]["id"]}' for crew,(a,b) in zip(C,best[1]))+'|'+str(best[0])
def copper(c):
    from collections import Counter
    balances,clearing,merchant=[o['json'] for o in c['observations']];bal=balances['opening'].copy();offset={}
    for t in {x['terminal'] for x in clearing['clock_calibration']}:
        offset[t]=Counter(x['raw']-x['trusted'] for x in clearing['clock_calibration'] if x['terminal']==t).most_common(1)[0][0]
    def convert(rate,m):
        n,d=clearing['rates'][rate];return (2*n*m+d)//(2*d)
    P={r['id']:r for r in merchant['events']};C={r['id']:r for r in clearing['credits']};R={r['id']:r for r in merchant['refunds']}
    pg=defaultdict(list);cg=defaultdict(list)
    for r in P.values():pg[r['terminal'],r['auth'],r['rate'],convert(r['rate'],r['minor'])].append(r)
    for r in C.values():cg[r['terminal'],r['auth'],r['rate'],r['settled_minor']].append(r)
    match={}
    for k,ps in pg.items():
        cs=cg[k];assert len(ps)==len(cs)
        ps.sort(key=lambda r:(r['time'],r['id']));cs.sort(key=lambda r:(r['raw_time']-offset[r['terminal']],r['id']))
        for p,c in zip(ps,cs):
            assert c['raw_time']-offset[c['terminal']]-p['time'] in (0,1)
            bal[p['source']]-=p['minor'];bal[c['destination']]+=c['settled_minor'];match[p['id']]=c
    for r in R.values():
        p=P[r['payment']];c=match[p['id']]
        bal[p['source']]+=r['minor'];bal[c['destination']]-=convert(p['rate'],r['minor'])
    out=[f'{a}:{v-bal[a]}' for a,v in sorted(balances['reported_close'].items()) if v!=bal[a]]
    assert len(out)==11
    return ','.join(out)
def column(c):
    d=c['observations'][0]['json'];n=7;perm=[];inv={}
    for j in range(n):
        for i in range(n):
            mapping={};ok=True
            for a,b in d['probes']:
                for x,y in zip(a[i::n],b[j::n]):
                    if y in mapping and mapping[y]!=x:ok=False;break
                    mapping[y]=x
                if not ok:break
            if ok:perm.append(i);inv.update(mapping);break
    out=''
    for k in range(0,len(d['target']),n):
        word=['']*n
        for j,y in enumerate(d['target'][k:k+n]):word[perm[j]]=inv[y]
        out+=''.join(word)
    return out[:d["length"]]
def logbook(c):
    from collections import Counter
    obs={o['name']:o['json'] for o in c['observations']};hdr=obs['headers.json'];groups=[]
    for name in ['amber.json','obsidian.json']:
        d=obs[name];offset=Counter(t['raw']-t['trusted'] for t in hdr['clock_calibration'] if t['medium']==name.split('.')[0]).most_common(1)[0][0]
        g=defaultdict(list)
        for t in d['fragments']:g[t['raw_time']-offset].append(t['fragment'])
        groups.append(g)
    valid={}
    for h in hdr['headers']:
        candidates=[[v for i in range(h['time']-2,h['time']+3) for v in g[i]] for g in groups]
        for a in candidates[0]:
            for b in candidates[1]:
                payload=a+b;raw=f'{h["id"]}|{h["sequence"]}|{h["time"]}|{payload}|{h["parent"]}'
                if hashlib.sha256(raw.encode()).hexdigest()==h['digest']:valid[h['digest']]=(h,payload)
    cur=hdr['terminal'];chain=[]
    for i in range(41,-1,-1):
        h,p=valid[cur];assert h['sequence']==i;chain.append((h['id'],p));cur=h['parent']
    chain.reverse()
    return ','.join(a for a,b in chain)+'|'+hashlib.sha256(''.join(b for a,b in chain).encode()).hexdigest()
def run():
    global prev
    solved=0
    for seq in range(1,len(lines)):
        s=decrypt(seq,prev)
        if not s.startswith('{'):
            assert seq==h['archive-record']['count'] and s.startswith('BYPASS_CTF{')
            print(f'Solved {solved} intermediate puzzles. Terminal record {seq}:',s,flush=True);return
        d=json.loads(s)
        print('batch',seq,[(c['record']) for c in d['cases']],flush=True)
        answers=[]
        for c in d['cases']:
            name=c['record']
            if name.startswith('Carry Cipher'):ans=carry(c)
            elif name.startswith('Mosaic of Salt'):ans=mosaic(c)
            elif name.startswith('Road Time Audit'):ans=road(c)
            elif name.startswith('Network Projection'):ans=network(c)
            elif name.startswith('Quiet Carrier'):ans=quiet(c)
            elif name.startswith('Factory Interlock'):ans=factory(c)
            elif name.startswith('Adjacent Powers'):ans=adjacent(c)
            elif name.startswith('Mixed Radix'):ans=mixed(c)
            elif name.startswith('Black Pendulum'):ans=pendulum(c)
            elif name.startswith('State Echo'):ans=state_echo(c)
            elif name.startswith('Sealed Cargo'):ans=cargo(c)
            elif name.startswith('Violet Transit'):ans=transit(c)
            elif name.startswith('Walking Survey'):ans=walking(c)
            elif name.startswith('Differential Stream'):ans=differential(c)
            elif name.startswith('Residue Chronicle'):ans=residue(c)
            elif name.startswith('Interference Spectrum'):ans=spectrum(c)
            elif name.startswith('Glass Orchard'):ans=glass(c)
            elif name.startswith('Weighted Syntax'):ans=syntax(c)
            elif name.startswith('Numbered Shares'):ans=shares(c)
            elif name.startswith('Two Half-Rounds'):ans=halfround(c)
            elif name.startswith('Prism Matrix'):ans=prism(c)
            elif name.startswith('Orphan Recurrence'):ans=orphan(c)
            elif name.startswith('Matching Vault'):ans=matching(c)
            elif name.startswith('Oblique Datum'):ans=oblique(c)
            elif name.startswith('Projection Calc'):ans=projection(c)
            elif name.startswith('Sequence Alignment'):ans=alignment(c)
            elif name.startswith('Unglossed Register'):ans=unglossed(c)
            elif name.startswith('Phantom Choir'):ans=choir(c)
            elif name.startswith('Sable Grammar'):ans=sable(c)
            elif name.startswith('Twofold Inventory'):ans=inventory(c)
            elif name.startswith('Rotated Bit Bus'):ans=bitbus(c)
            elif name.startswith('Causal Order'):ans=causal(c)
            elif name.startswith('Reordered Alphabet'):ans=reordered(c)
            elif name.startswith('Reservoir Relay'):ans=relay(c)
            elif name.startswith('Signed Road Register'):ans=signedroad(c)
            elif name.startswith('Phase Mesh'):ans=phase(c)
            elif name.startswith('Spectrum Card'):ans=spectrum_card(c)
            elif name.startswith('Cold Constellation'):ans=constellation(c)
            elif name.startswith('Fragmented Seating'):ans=seating(c)
            elif name.startswith('Mutual Preference'):ans=mutual(c)
            elif name.startswith('Archive of Echoes'):ans=echoes(c)
            elif name.startswith('Sparse Quadratic'):ans=quadratic(c)
            elif name.startswith('Perspective Survey'):ans=perspective(c)
            elif name.startswith('Fracture Plane'):ans=fracture(c)
            elif name.startswith('Resonance Kernel'):ans=resonance(c)
            elif name.startswith('Balanced Severance'):ans=severance(c)
            elif name.startswith('Ghost Instrument'):ans=ghost(c)
            elif name.startswith('Line of Sight'):ans=sight(c)
            elif name.startswith('Circular Bloom'):ans=bloom(c)
            elif name.startswith('Feedback Alphabet'):ans=feedback(c)
            elif name.startswith('Locked Circuit'):ans=maze(c)
            elif name.startswith('Ivory Mosaic'):ans=ivory(c)
            elif name.startswith('Erased Stripes'):ans=stripes(c)
            elif name.startswith('Projective Alphabet'):ans=projective(c)
            elif name.startswith('Cipher Cages'):ans=cages(c)
            elif name.startswith('Lane Permutation'):ans=lane(c)
            elif name.startswith('Feedback Cell'):ans=feedback_cell(c)
            elif name.startswith('Serpentine Film'):ans=serpentine(c)
            elif name.startswith('Interaction Ghost'):ans=interaction(c)
            elif name.startswith('Congruence Matrix'):ans=congruence(c)
            elif name.startswith('Meridian Ash'):ans=meridian(c)
            elif name.startswith('Blackout Timetable'):ans=blackout(c)
            elif name.startswith('Threefold Budget'):ans=threefold(c)
            elif name.startswith('Unwritten Parities'):ans=parities(c)
            elif name.startswith('State Bus'):ans=statebus(c)
            elif name.startswith('Stripe Morgue'):ans=morgue(c)
            elif name.startswith('Trajectory Forge'):ans=trajectory(c)
            elif name.startswith('Residue Mirror'):ans=mirror(c)
            elif name.startswith('Relative Datum'):ans=relative(c)
            elif name.startswith('Polyform Foundry'):ans=polyform(c)
            elif name.startswith('Fractional Press'):ans=fractional(c)
            elif name.startswith('Root Register'):ans=roots(c)
            elif name.startswith('Exponent Ledger'):ans=exponent(c)
            elif name.startswith('Drift Register'):ans=drift(c)
            elif name.startswith('Split Codeword'):ans=splitcode(c)
            elif name.startswith('Hidden Dendrite'):ans=dendrite(c)
            elif name.startswith('Anonymous Scans'):ans=scans(c)
            elif name.startswith('Scarred Inscription'):ans=scarred(c)
            elif name.startswith('Trellis Echo'):ans=trellis(c)
            elif name.startswith('Circular Multiplication'):ans=circular(c)
            elif name.startswith('Drifted Public Clocks'):ans=drifted(c)
            elif name.startswith('Composite Register'):ans=composite(c)
            elif name.startswith('Triangular Function'):ans=triangular(c)
            elif name.startswith('Serial Operators'):ans=serial(c)
            elif name.startswith('Anisotropic Survey'):ans=anisotropic(c)
            elif name.startswith('Coupled Placement'):ans=coupled(c)
            elif name.startswith('Subset Transcript'):ans=subset(c)
            elif name.startswith('Latent Channel'):ans=latent(c)
            elif name.startswith('Overlapping Export'):ans=overlap(c)
            elif name.startswith('Single-Pass Itinerary'):ans=itinerary(c)
            elif name.startswith('Red Dispatch'):ans=dispatch_rig(c)
            elif name.startswith('Copper Ledger'):ans=copper(c)
            elif name.startswith('Column Cipher'):ans=column(c)
            elif name.startswith('Last Logbook'):ans=logbook(c)
            else:
                print(c['specification'])
                for o in c['observations']:
                    print(o['name'],str(o.get('json',o.get('text','base64')))[:1500])
                raise ValueError('Unknown puzzle: '+name)
            for o in c['observations']:
                j=o.get('json')
                if isinstance(j,dict) and 'answer_sha256' in j:
                    assert hashlib.sha256(ans.encode()).hexdigest()==j['answer_sha256'], name
            solved+=1
            print(name,ans[:200],flush=True)
            answers.append(ans)
        prev='\n'.join(answers)
if __name__=='__main__':run()
