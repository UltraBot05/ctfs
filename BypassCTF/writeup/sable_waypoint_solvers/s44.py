from drv import *
import base64,zlib as Z,collections
a,b=load(44);card=a['directory-card.json'];B=set()
def dec(pay,tag,o,rev):
    p=bytes(x^((tag^(o*29))&255) for x in pay)
    if len(p)%2:return
    out=bytearray();v=0
    for i in range(0,len(p),2):
        c,d=(p[i],p[i+1]) if rev=='A' else (p[i+1],p[i])
        if c==0:return
        for _ in range(c):v^=d;out.append(v)
    return bytes(out)
for n,o in a.items():
    if n.startswith('frag'):
        r=base64.b64decode(o['base64'])
        for rev in 'AB':
            if rev=='A':t,k,l,c=r[0],r[1],int.from_bytes(r[2:4],'little'),int.from_bytes(r[4:8],'little')
            else:c,k,t,l=int.from_bytes(r[:4],'big'),r[4],r[5],int.from_bytes(r[6:8],'big')
            if l==len(r)-8:
                p=dec(r[8:],t,k,rev)
                if p is not None and Z.crc32(p)==c:B.add((t,k,c,p))
print(len(B));by=collections.defaultdict(list)
for x in B:by[x[2]&255,x[1]].append(x)
S=[];cnt=0
def rec(pos,x,ch):
    global cnt;cnt+=1
    if pos==0:
        if x[0]==0:
            d=b''.join(q[3] for q in ch[::-1])
            if hashlib.sha256(d).hexdigest()==card['archive_sha256']:S.append(d)
        return
    for y in by[x[0],(pos-1)%8]:rec(pos-1,y,ch+[y])
for x in B:
    if x[2]==card['terminal_crc32'] and x[1]==(card['blocks']-1)%8:rec(card['blocks']-1,x,[x])
print(cnt,len(S),S[0][:60])
g=b['gate-experiments.json'];b=b['network.json'];G={}
for q in g['gates']:
    s=[(p,f,k) for p in range(3,10) for f in range(p) for k in range(1,p) if sum(((t-f)%p<k)!=bool(v) for t,v in q['observations'])==q['faults']];print(q['gate'],s);G[q['gate']]=s[0]
E=collections.defaultdict(list);ix={x:i for i,x in enumerate(b['nodes'])}
for e in b['edges']:E[ix[e[1]]].append(e);assert ix[e[1]]<ix[e[2]]
N=len(ix);cp=[ix[x] for x in b['checkpoints']];full=sum(1<<c for c in {e[7] for e in b['edges']})
lab=[collections.defaultdict(list) for _ in range(N)];lab[0][(None,0,0,0)]=[(0,0,0,0,(0,),'')]
def add(S,l):
    for m in S:
        if all(m[i]<=l[i] for i in range(4)) and (m[0]<l[0] or m[4:]<=l[4:]):return
    S[:]=[m for m in S if not(all(l[i]<=m[i] for i in range(4)) and (l[0]<m[0] or l[4:]<=m[4:]))]+[l]
fin=[]
for u in range(N):
    for (c0,ms,st,vo),Q in lab[u].items():
        if u in cp:st+=1
        for co,t,en,ri,path,vid in Q:
            if u==N-1:
                if ms==full and st==2 and vo:fin.append((co,t,path,vid))
                continue
            for i,_,w,toll,dur,ee,rr,c,ga in E[u]:
                p,f,k=G[ga];d=t
                while (d-f)%p>=k:d+=1
                T=d+dur;v=ix[w]
                if T>b['deadline'] or en+ee>b['energy'] or ri+rr>b['risk'] or v>cp[0] and st<1 or v>cp[1] and st<2:continue
                q=co+toll+(b['change_fee'] if c0 is not None and c!=c0 else 0)
                add(lab[v][(c,ms|1<<c,st,vo)],(q,T,en+ee,ri+rr,path+(v,),vid))
                if st>=1 and not vo and c==b['permit_color']:add(lab[v][(c,ms|1<<c,st,1)],(q-min(toll,b['permit_discount']),T,en+ee,ri+rr,path+(v,),i))
co,t,p,v=min(fin)
A2=';'.join(f'{k}:{x},{y},{z}' for k,(x,y,z) in sorted(G.items()))+'|'+'>'.join(b['nodes'][x] for x in p)+f'|{v}|{co}|{t}';print(A2)
go(44,[S[0].decode(),A2])
