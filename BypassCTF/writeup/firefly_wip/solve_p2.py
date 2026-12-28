import struct, json, hashlib, base64
raw=open('rec1.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
sf=recs[1]['observations'][0]['json']
W=sf['width']; ALPHA=sf['alphabet']; rows=sf['rows']; indices=sf['indices']
target=sf['answer_sha256']

def build(mask_on, rev_by, order):
    srt=sorted(rows,key=lambda r:r[0])
    grid=[]
    for r in srt:
        y,px,m=r[0],list(r[1]),r[2]
        mask=m^17
        if mask_on: px=[p^mask for p in px]
        odd = (y%2==1) if rev_by=='y' else (srt.index(r)%2==1)
        if odd: px=px[::-1]
        grid.append(px)
    flat=[]
    if order=='row':
        for g in grid: flat+=g
    else:
        for c in range(W):
            for g in grid: flat.append(g[c])
    try: sel=[flat[k] for k in indices]
    except: return None
    if any(v>=len(ALPHA) for v in sel): return None
    s=''.join(ALPHA[v] for v in sel)
    # try as base32 decode, and as direct
    outs={'direct':s}
    try: outs['b32']=base64.b32decode(s+'='*((8-len(s)%8)%8)).decode('ascii')
    except: pass
    return outs

for mask_on in (True,False):
  for rev_by in ('y','idx'):
    for order in ('row','col'):
        r=build(mask_on,rev_by,order)
        if not r: continue
        for how,msg in r.items():
            h=hashlib.sha256(msg.encode('ascii','ignore')).hexdigest()
            if h==target:
                print('SOLVED mask=%s rev=%s order=%s how=%s'%(mask_on,rev_by,order,how))
                print('MESSAGE:',repr(msg))
                open('ans2.txt','w').write(msg)
print('done p2')
