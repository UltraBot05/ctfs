# Aster Meridian — Full CTF Writeup

**Challenge:** Aster Meridian (250 pts)  
**Author:** jasuskixd  
**Flag format:** `BYPASS_CTF{...}`  
**Outcome:** Solved. The final flag is produced by decrypting the 61st archive record, not by wrapping the map's first decoded text.

## The flag

```text
BYPASS_CTF{aster_meridian_4736c9080580fed527069271c3a36b3f}
```

## The short version

The challenge looks like one enormous map puzzle at first. There is a letter atlas, six little plates, and a table of distances between them. Solving that visual puzzle gives a dispatch string:

```text
DISPATCH-01629CC0CE001A579D554B8DF018F5B5DD0F5FD99705ACAD
```

That string **isn't the flag**. This was the big trap: a nicely formatted `DISPATCH-...` value looks like a final answer, but the challenge has another entire layer. The PNG actually contains 61 custom `aSTr` chunks, one for each encrypted archive record. The dispatch string is the *starting decryption key* for record 1.

Each of the first 60 records is an HTML bulletin containing two little computational puzzles. Solve both, serialize their answers *exactly* as requested, join those answers with a newline (`\n`), and use that combined text to decrypt the next record. We repeated that process through record 60, and record 61 decrypted to the flag shown above.

I verified this with a second complete run of the portable solver supplied below.

## Stage 1 — Reading the map

The map has a 96×96 letter atlas. Its characters use the 32-symbol Base32 alphabet (`A–Z`, `2–7`). The six plates contain numbered waypoints and match small colored patches of that atlas. A distance table helps place the patches correctly. One distance is intentionally damaged: `CD = 1901` should be `1764`.

After finding the proper positions and orientations, read the characters beneath each numbered waypoint, in order, from plates A through F. The result is Base32 text. Decoding it yields the `DISPATCH-...` seed above.

![Reduced visual reference of the map](atlas_visual_reference.png)

*Image note:* This is the downscaled visual reference recovered from the earlier scratchpad, not the original byte-for-byte PNG. It is for understanding the map only. The hidden encrypted records were preserved separately in `aster_record_chunks.zip`.

## Stage 2 — The hidden records

The original PNG contains **61 nonstandard `aSTr` chunks**. Each chunk has a big-endian sequence number and an encrypted record payload. The accompanying `aster_record_chunks.zip` contains those encrypted payloads after extraction. Using that ZIP avoids altering or recompressing the original image, which could destroy the hidden chunks.

For record number `i`, the decryption is:

```python
keystream = hashlib.shake_256(
    b"AM" + i.to_bytes(4, "big") + previous_answer.encode("utf-8")
).digest(len(ciphertext))

compressed = bytes(a ^ b for a, b in zip(ciphertext, keystream))
html = zlib.decompress(compressed).decode("utf-8")
```

For the first record, `previous_answer` is the decoded dispatch string. For every following record, it is the exact canonical answer to the previous record's two puzzles, joined with one newline. A wrong answer means the next record fails to decompress correctly.

That is also our most useful integrity check: **60 consecutive decryptions worked**, one after another. No scoreboard feedback or guessed hash is involved in that verification.

## Stage 3 — Solving the chain

There are 60 puzzle bulletins, with two puzzles in each, but thankfully **many puzzle types repeat**. We wrote reusable solvers for the types rather than solving every recurrence manually.

Some representative techniques:

| Puzzle family | How it was solved |
|---|---|
| Affine and permutation encodings | Recover mapping from redundant calibration pairs and verify embedded SHA-256 digests. |
| Broken records, archives and diagnostic logs | Use the actual CRCs, parity, ordering and chain links; do not assume every valid fragment belongs to the intended record. |
| Star maps, scans, and geometry | Match transformed point clouds, solve exact coordinate systems and use redundant observations to reject false measurements. |
| Rigid scheduling and resource routes | Branch-and-bound, minimum-cost flow, MILP and stateful shortest paths with deadline/resource constraints. |
| Nonograms, Latin grids and other CSPs | Generate or encode candidate states and enforce all row, column and global constraints. |
| Graphs, trees and optimized structures | Reconstruct median-consistent hierarchies and solve exact minimization problems. |
| Text and symbol systems | Recover codebooks from calibration examples and validate decoded messages with hashes or CRC32. |

A couple of specific places where a simplistic approach would have failed:

- The map's `DISPATCH` string is a **seed**, not the final flag.
- The affine sensor puzzle includes a coherent *wrong* model that has **more** rows than the genuine model, so naive majority voting picks the wrong coefficients.
- The 8-bit permutation, Base32, and record-reassembly puzzles have corrupted retransmissions; CRCs and archive SHA-256 are necessary.
- The transit puzzles require checkpoints in order, a one-time voucher, gate opening times, and every color; finding an ordinary cheapest path isn't enough.
- For exact 11-object placement, we used the included C++ branch-and-bound solver rather than guessing a site assignment.

## Stage 4 — Record 61 and the flag

Once record 60's answers are correct, using them as the seed for record 61 gives **plain UTF-8 flag text** rather than another HTML puzzle.

The final lines of the independently rerun solver are:

```text
rec 60 titles=['Last Logbook: Anonymous Media', 'Ivory Mosaic: Missing Runs']
RECORD 61 is NOT html -> likely FLAG:
'BYPASS_CTF{aster_meridian_4736c9080580fed527069271c3a36b3f}'
```

## Reproduce everything

Put these files in the same folder:

```text
Aster_Meridian/
├── aster_record_chunks.zip
├── solve.py
├── nonogram.py
├── routes.py
├── placement_generic.py
├── bb.cpp
└── atlas_visual_reference.png   (optional, for the Markdown picture)
```

You need Python 3, `numpy`, `scipy`, `sympy`, and `g++`. On Linux, `g++` is part of the standard C++ build tools; on Windows, MSYS2/MinGW-w64 works. The Python packages can be installed with:

```powershell
python -m pip install numpy scipy sympy
```

Run the full chain:

```powershell
python solve.py
```

The full script will print `rec 1` through `rec 60` as it solves, then the flag in record 61. The generated C++ solver is compiled automatically when needed for the repeated Coupled Placement puzzle.

**Important:** The encrypted `aster_record_chunks.zip` is challenge *input data*, not source code. Its 61 ciphertexts are included in the reproduction ZIP alongside this writeup. There are no external online APIs or challenge-server requests in the solver.

## Complete code (nothing left out)

The complete solution is split into five small source files for readability. **Every one of those files is reproduced below**, so you can copy each code block into a file with the stated filename. The `solve.py` file is long because it implements all the distinct puzzle types across sixty records. For convenience, the ZIP bundle also includes the same source files.

### `solve.py`

```python
import struct, zlib, hashlib, json, re, sys

from pathlib import Path
PNG=str(Path(__file__).resolve().parent / "aster_record_chunks.zip")

def load_chunks():
    if PNG.endswith(".zip"):
        import zipfile
        with zipfile.ZipFile(PNG) as f:
            return {int(p.split("/")[-1].split(".")[0]):f.read(p) for p in f.namelist() if p.startswith("records/") and p.endswith(".bin")}
    d=open(PNG,"rb").read(); off=8; ch={}
    while off<len(d):
        ln=struct.unpack(">I",d[off:off+4])[0]; typ=d[off+4:off+8]
        if typ==b"aSTr":
            p=d[off+8:off+8+ln]; ch[struct.unpack(">I",p[:4])[0]]=p[4:]
        if typ==b"IEND": break
        off+=12+ln
    return ch

def decrypt(ch, seq, prev):
    ct=ch[seq]
    k=hashlib.shake_256(b"AM"+struct.pack(">I",seq)+prev.encode()).digest(len(ct))
    return zlib.decompress(bytes(a^b for a,b in zip(ct,k))).decode('utf-8')

def parse(html):
    arts=[]
    for m in re.finditer(r'<article>(.*?)</article>', html, re.S):
        body=m.group(1)
        title=re.search(r'<h2>(.*?)</h2>', body, re.S).group(1)
        pre=re.search(r'<pre>(.*?)</pre>', body, re.S)
        pre=pre.group(1) if pre else ""
        js=re.search(r'<script type="application/json">(.*?)</script>', body, re.S)
        data=json.loads(js.group(1)) if js else None
        arts.append({"title":title,"pre":pre,"data":data})
    return arts

# ---------- solvers ----------
def solve_coloring(data, pre):
    g=data[0]["json"]; edges=g["edges"]; costs=g["costs"]; n=len(costs); K=len(costs[0])
    adj=[[] for _ in range(n)]
    for a,b in edges: adj[a].append(b); adj[b].append(a)
    # Phase A: min cost via B&B in vertex order with admissible bound
    INF=float('inf')
    best=[INF]
    def lb(i,color,costacc):
        # lower bound: costacc + sum over unassigned of min feasible given assigned neighbors
        tot=costacc
        for v in range(i,n):
            mn=INF
            for c in range(K):
                ok=True
                for u in adj[v]:
                    if u<v and u<i and color[u]==c: ok=False;break
                if ok: mn=min(mn,costs[v][c])
            tot+=mn
        return tot
    color=[-1]*n
    # Phase A
    def dfsA(i,acc):
        if acc>=best[0]: return
        if i==n: best[0]=acc; return
        if lb(i,color,acc)>=best[0]: return
        order=sorted(range(K), key=lambda c:costs[i][c])
        for c in order:
            ok=all(not(u<i and color[u]==c) for u in adj[i])
            if not ok: continue
            color[i]=c; dfsA(i+1,acc+costs[i][c]); color[i]=-1
    dfsA(0,0)
    Cstar=best[0]
    # Phase B: lex-smallest with cost==Cstar
    res=[None]
    color=[-1]*n
    def dfsB(i,acc):
        if res[0] is not None: return
        if acc>Cstar: return
        if lb(i,color,acc)>Cstar: return
        if i==n:
            if acc==Cstar: res[0]=color[:]
            return
        for c in range(K):
            ok=all(not(u<i and color[u]==c) for u in adj[i])
            if not ok: continue
            color[i]=c; dfsB(i+1,acc+costs[i][c]); color[i]=-1
            if res[0] is not None: return
    dfsB(0,0)
    assign=res[0]
    return f"{Cstar}|"+"".join(str(x) for x in assign)

def solve_statebus(data, pre):
    j=data[0]["json"]; probes=j["probes"]; target=j["target"]
    # per state: out_of_input[s][i]=o ; next[s][i]=ns ; inv: input giving output o at state s
    nstate=max(max(p[0],p[3]) for p in probes)+1
    outmap={}; nxt={}
    for s,i,o,ns in probes:
        outmap[(s,i)]=o; nxt[(s,i)]=ns
    # build inverse output->input per state
    inv={}
    for (s,i),o in outmap.items():
        inv[(s,o)]=i
    s=0; inp=[]
    for o in target:
        i=inv[(s,o)]
        inp.append(i)
        s=nxt[(s,i)]
    ans="".join(str(x) for x in inp)
    exp=j.get("answer_sha256")
    if exp:
        assert hashlib.sha256(ans.encode()).hexdigest()==exp, ("statebus mismatch", ans)
    return ans

import base64 as _b64
import numpy as _np
def _ppm(b64):
    raw=_b64.b64decode(b64)
    # header P6\n24 24\n255\n
    assert raw[:2]==b"P6"
    idx=0; parts=[];
    # parse 3 tokens after P6
    i=2; toks=[]
    while len(toks)<3:
        while raw[i] in b" \t\n\r": i+=1
        j=i
        while raw[j] not in b" \t\n\r": j+=1
        toks.append(int(raw[i:j])); i=j
    i+=1 # single whitespace after maxval
    w,h,mx=toks
    arr=_np.frombuffer(raw[i:i+w*h*3],dtype=_np.uint8).astype(int).reshape(h,w,3)
    return arr

def _edges(img):
    # clockwise, 22 non-corner pixels each: T(L->R),R(T->B),B(R->L),L(B->T)
    T=img[0,1:23,:]; R=img[1:23,23,:]; B=img[23,22:0:-1,:]; L=img[22:0:-1,0,:]
    return [T,R,B,L]  # indices 0=T,1=R,2=B,3=L
def _rot_cw(img,k): return _np.rot90(img,(-k)%4)
def _dark(edge): return bool((edge<=6).all())

def solve_mosaic(data, pre):
    card=None; tiles={}
    for d in data:
        if d["name"].endswith("mural-card.json"): card=d["json"]
        elif d["name"].startswith("tiles/"):
            tid=d["name"][len("tiles/"):-4]; tiles[tid]=_ppm(d["base64"])
    size=card["size"]; thr=card["threshold"]; anchor=card["anchor"]
    # precompute edges & dark per tile per rotation
    E={}; D={}
    for tid,img in tiles.items():
        for k in range(4):
            ed=_edges(_rot_cw(img,k)); E[(tid,k)]=ed; D[(tid,k)]=[_dark(e) for e in ed]
    # dark pattern needed at (r,c): T,R,B,L
    def need(r,c): return (r==0, c==size-1, r==size-1, c==0)
    # candidates by dark pattern
    from collections import defaultdict
    bypat=defaultdict(list)
    for tid in tiles:
        for k in range(4):
            bypat[tuple(D[(tid,k)])].append((tid,k))
    def match(e1,e2): return int(_np.abs(e1-e2[::-1]).sum())
    grid=[[None]*size for _ in range(size)]
    used=set()
    cells=[(r,c) for r in range(size) for c in range(size)]
    def bt(idx):
        if idx==len(cells): return True
        r,c=cells[idx]
        pat=need(r,c)
        if r==0 and c==0:
            cands=[(anchor,k) for k in range(4) if tuple(D[(anchor,k)])==pat]
        else:
            cands=bypat[pat]
        for tid,k in cands:
            if tid in used: continue
            if r>0:
                up=grid[r-1][c]
                if match(E[(tid,k)][0], E[up][2])>thr: continue
            if c>0:
                lf=grid[r][c-1]
                if match(E[(tid,k)][3], E[lf][1])>thr: continue
            grid[r][c]=(tid,k); used.add(tid)
            if bt(idx+1): return True
            used.discard(tid); grid[r][c]=None
        return False
    ok=bt(0)
    assert ok, "mosaic unsolved"
    out=[]
    for r in range(size):
        for c in range(size):
            tid,k=grid[r][c]; out.append(f"{tid}:{k}")
    return ",".join(out)

def _orientations(cells):
    outs=[]
    for refl in (False,True):
        for rot in range(4):
            pts=[]
            for (x,y) in cells:
                X,Y=(-x,y) if refl else (x,y)
                for _ in range(rot): X,Y=(-Y,X)
                pts.append((X,Y))
            mnx=min(p[0] for p in pts); mny=min(p[1] for p in pts)
            norm=frozenset((p[0]-mnx,p[1]-mny) for p in pts)
            outs.append(norm)
    # dedup
    return list(set(outs))

def solve_polyform(data, pre, sortkey=lambda c:(c[1],c[0]), fmt=lambda c:f"{c[0]}.{c[1]}"):
    j=data[0]["json"]; W=j["width"]; H=j["height"]; holes=set(tuple(x) for x in j["holes"])
    pieces=j["pieces"]; anchors=j["anchors"]
    board=set((a,b) for a in range(H) for b in range(W)) if False else None
    # board cells: coordinate convention (a,b) with a in range(?), use both <max dims (square here)
    allcells=set((a,b) for a in range(W) for b in range(H)) - holes
    # placements per piece covering its anchor
    place={}
    for pid,cells in pieces.items():
        anc=tuple(anchors[pid]); opts=set()
        for orient in _orientations(cells):
            for (cx,cy) in orient:
                # translate so this cell lands on anchor
                dx=anc[0]-cx; dy=anc[1]-cy
                cov=frozenset((x+dx,y+dy) for (x,y) in orient)
                if anc in cov and cov<=allcells:
                    opts.add(cov)
        place[pid]=list(opts)
    pids=list(pieces.keys())
    # order by fewest placements
    order=sorted(pids, key=lambda p:len(place[p]))
    occ=set(); assign={}
    tot=sum(len(c) for c in pieces.values())
    def bt(i):
        if i==len(order): return len(occ)==len(allcells)
        p=order[i]
        for cov in place[p]:
            if occ & cov: continue
            occ.update(cov); assign[p]=cov
            if bt(i+1): return True
            occ.difference_update(cov); del assign[p]
        return False
    assert tot==len(allcells), (tot,len(allcells))
    ok=bt(0); assert ok, "polyform unsolved"
    parts=[]
    for pid in sorted(pieces.keys()):
        cs=sorted(assign[pid], key=sortkey)
        parts.append(pid+":"+",".join(fmt(c) for c in cs))
    return "|".join(parts)

def solve_bitbus(data, pre):
    j=data[0]["json"]; probes=j["probes"]; target=j["target"]
    P=[None]*32; M=[0]*32
    for oj in range(32):
        best=None
        for s in range(32):
            for m in (0,1):
                cnt=sum(1 for (i,o) in probes if ((o>>oj)&1)==(((i>>s)&1)^m))
                if best is None or cnt>best[0]: best=(cnt,s,m)
        P[oj]=best[1]; M[oj]=best[2]
    assert sorted(P)==list(range(32)), ("not a permutation",P)
    msg=b""
    for o in target:
        inv=0
        for oj in range(32):
            bit=((o>>oj)&1)^M[oj]
            inv|=bit<<P[oj]
        msg+=inv.to_bytes(4,"little")
    ans=msg.decode("latin1")
    exp=j.get("answer_sha256")
    if exp: assert hashlib.sha256(ans.encode()).hexdigest()==exp,("bitbus",ans)
    return ans

def solve_drift(data, pre):
    from collections import Counter
    j=data[0]["json"]; cal=j["calibration"]; events=j["events"]
    gains=j["gain_options"]; plo,phi=j["step_period_bounds"]; blo,bhi=j["bias_bounds"]; bad=j["bad_per_device"]
    bydev={}
    for c in cal: bydev.setdefault(c["device"],[]).append((c["reference"],c["raw"]))
    params={}
    for dev,pts in bydev.items():
        best=None
        for g in gains:
            for p in range(plo,phi+1):
                bs=[raw-g*t-(t//p) for t,raw in pts]
                b,cnt=Counter(bs).most_common(1)[0]
                if blo<=b<=bhi and cnt>=len(pts)-bad:
                    if best is None or cnt>best[0]: best=(cnt,g,b,p)
        assert best, ("drift fit fail",dev)
        params[dev]=(best[1],best[2],best[3])
    def invert(g,b,p,raw):
        lo,hi=0,10**9
        while lo<hi:
            mid=(lo+hi)//2
            if g*mid+b+(mid//p)<raw: lo=mid+1
            else: hi=mid
        assert g*lo+b+(lo//p)==raw,("no t",g,b,p,raw)
        return lo
    evs=[]
    for e in events:
        g,b,p=params[e["device"]]; t=invert(g,b,p,e["raw"]); evs.append((t,e["id"]))
    evs.sort()
    ids=",".join(i for _,i in evs)
    cals=";".join(f"{d}:{params[d][0]},{params[d][1]},{params[d][2]}" for d in sorted(params))
    return ids+"|"+cals

SOLVERS={
 "Interference Spectrum": solve_coloring,
 "State Bus": solve_statebus,
 "Mosaic of Salt: Damaged Tesserae": solve_mosaic,
 "Polyform Foundry": solve_polyform,
 "Rotated Bit Bus": solve_bitbus,
 "Drift Register": solve_drift,
}

def solve_overlap(data, pre):
    j=data[0]["json"]; recs=j["records"]; indices=j["indices"]
    L=101; S=[None]*L
    for start,rot,frag in recs:
        n=len(frag)
        for k in range(n):
            val=frag[(k-rot)%n]; pos=(start+k)%L
            if S[pos] is not None: assert S[pos]==val,("overlap mismatch",pos)
            S[pos]=val
    ans=",".join(str(S[i]) for i in indices)
    exp=j.get("answer_sha256")
    if exp: assert hashlib.sha256(ans.encode()).hexdigest()==exp,("overlap",ans)
    return ans

def solve_seating(data, pre):
    j=data[0]["json"]; names=j["names"]; cons=j["constraints"]
    idx={nm:i for i,nm in enumerate(names)}
    N=len(names)
    # constraints as checks between two name-indices
    checks=[]
    for c in cons:
        a=idx[c["a"]]; b=idx[c["b"]]; k=c["kind"]; v=c["value"]
        checks.append((a,b,k,v))
    def ok(pa,pb,k,v):
        d=abs(pa-pb)
        if k=="distance": return d==v
        if k=="parity": return d%2==v
        if k=="gap": return d>=v
        if k=="before": return pa<pb
        return True
    # per-pair constraints indexed
    bypair={}
    for a,b,k,v in checks: bypair.setdefault((min(a,b),max(a,b)),[]).append((a,b,k,v))
    pos=[-1]*N; usedslot=[False]*N; sols=[]
    def bt(i):
        if len(sols)>1: return
        if i==N: sols.append(pos[:]); return
        for s in range(N):
            if usedslot[s]: continue
            pos[i]=s; good=True
            for jj in range(i):
                key=(min(i,jj),max(i,jj))
                for a,b,k,v in bypair.get(key,[]):
                    if not ok(pos[a],pos[b],k,v): good=False;break
                if not good: break
            if good:
                usedslot[s]=True; bt(i+1); usedslot[s]=False
            pos[i]=-1
    bt(0)
    assert len(sols)==1,("seating sols",len(sols))
    arr=[None]*N
    for nameidx,slot in enumerate(sols[0]): arr[slot]=names[nameidx]
    return ",".join(arr)

SOLVERS["Overlapping Export"]=solve_overlap
SOLVERS["Fragmented Seating"]=solve_seating

def solve_clocks(data, pre):
    import itertools
    from collections import Counter
    j=data[0]["json"]; tp=j["tie_points"]; targets=j["targets"]
    bych={}
    for ch,x,y in tp: bych.setdefault(ch,[]).append((x,y))
    params={}
    for ch,pts in bych.items():
        best=None
        # try triples to get integer quadratic
        seen=set()
        for p3 in itertools.combinations(range(len(pts)),3):
            (x1,y1),(x2,y2),(x3,y3)=[pts[i] for i in p3]
            # solve a,b,c
            den=(x1-x2)*(x1-x3)*(x2-x3)
            if den==0: continue
            a_num=x3*(y2-y1)+x2*(y1-y3)+x1*(y3-y2)
            if a_num%den!=0: continue
            a=a_num//den
            if a<=0: continue
            b_num=x3*x3*(y1-y2)+x2*x2*(y3-y1)+x1*x1*(y2-y3)
            if b_num%den!=0: continue
            b=b_num//den
            c=y1-a*x1*x1-b*x1
            key=(a,b,c)
            if key in seen: continue
            seen.add(key)
            inl=sum(1 for (x,y) in pts if a*x*x+b*x+c==y)
            if best is None or inl>best[0]: best=(inl,a,b,c)
        params[ch]=best[1:]
    out=[]
    for ch,local in targets:
        a,b,c=params[ch]
        # solve a t^2+b t+c=local, t in [0,100000)
        import math
        disc=b*b-4*a*(c-local)
        t=None
        if disc>=0:
            s=math.isqrt(disc)
            for ss in (s-1,s,s+1):
                if ss*ss==disc:
                    for sign in (1,-1):
                        num=-b+sign*ss
                        if num%(2*a)==0:
                            tt=num//(2*a)
                            if 0<=tt<100000 and a*tt*tt+b*tt+c==local: t=tt
        assert t is not None,("clock target",ch,local)
        out.append(str(t))
    ans=",".join(out)
    exp=j.get("answer_sha256")
    if exp: assert hashlib.sha256(ans.encode()).hexdigest()==exp,("clocks",ans)
    return ans
SOLVERS["Drifted Public Clocks"]=solve_clocks

def solve_grammar(data, pre):
    from collections import defaultdict
    j=data[0]["json"]; ex=j["examples"]; queries=j["queries"]
    tsuf={'um':'present','es':'future','ak':'past'}; nsuf={'il':'one','or':'many'}
    nmean={}; vmean={}
    for e in ex:
        ws=e['utterance'].split(); g=e['gloss']; subj,sn,vb,obj,on,tn=g
        for w in ws:
            suf=w[-2:]
            if suf in tsuf:
                st=w[:-2]
                if vb!='?': vmean[st]=vb
            elif w.startswith('qu'):
                st=w[2:-2]
                if subj!='?': nmean[st]=subj
            elif w.startswith('za'):
                st=w[2:-2]
                if obj!='?': nmean[st]=obj
    out=[]
    for q in queries:
        ws=q.split(); subj=sn=vb=obj=on=tn=None
        for w in ws:
            suf=w[-2:]
            if suf in tsuf:
                tn=tsuf[suf]; vb=vmean.get(w[:-2],'?')
            elif w.startswith('qu'):
                sn=nsuf[suf]; subj=nmean.get(w[2:-2],'?')
            elif w.startswith('za'):
                on=nsuf[suf]; obj=nmean.get(w[2:-2],'?')
        out.append("-".join([subj,sn,vb,obj,on,tn]))
    return "|".join(out).lower()
SOLVERS["Sable Grammar: Fractured Dialects"]=solve_grammar


def solve_ghost(data, pre):
    import numpy as np
    j=data[0]['json']; rows=j['rows']; n=len(rows)
    X=np.array([r['features'] for r in rows],dtype=np.int64)
    y=np.array([r['output'] for r in rows],dtype=np.int64)
    for u in range(j['features']):
        for v in range(u+1,j['features']):
            xx=np.column_stack([np.ones(n,dtype=np.int64),X,X[:,u]*X[:,v]])
            rng=np.random.default_rng(4711+100*u+v)
            for _ in range(8000):
                pick=rng.choice(n,size=8,replace=False)
                if np.linalg.matrix_rank(xx[pick])!=8: continue
                co=np.linalg.solve(xx[pick].astype(float),y[pick].astype(float))
                if np.max(np.abs(co))>j['bound']+0.5: continue
                coeff=np.rint(co).astype(np.int64)
                if not np.allclose(co,coeff,atol=1e-7):continue
                good=xx@coeff==y
                if good.sum()==n-j['corrupt_rows']:
                    bad=sorted(r['id'] for r,g in zip(rows,good) if not g)
                    return f'{u},{v}|'+','.join(map(str,coeff))+'|'+','.join(bad)
    raise ValueError('no regression model')

def solve_film(data,pre):
    import numpy as np, base64
    j=data[0]['json']; raw=base64.b64decode(data[1]['base64'])
    img=np.frombuffer(raw.split(b'\n',3)[3],dtype=np.uint8).reshape(j['height'],j['width'],3)[:,:,0]
    means={d['nibble']:sorted(d['samples'])[1] for d in j['calibration']}
    nibbles=[]
    for row,shift in zip(img,j['row_left_shifts']):
        for v in np.roll(row,shift):
            nibbles.append(min(means,key=lambda k:abs(means[k]-int(v))))
    archive=bytes((nibbles[i]<<4)|nibbles[i+1] for i in range(0,len(nibbles),2))[:j['size']]
    assert hashlib.sha256(archive).hexdigest()==j['archive_sha256']
    return archive[256:304].decode('ascii')

SOLVERS['Interaction Ghost']=solve_ghost
SOLVERS['Calibration Film']=solve_film

def solve_record(arts):
    answers=[]
    for a in arts:
        f=SOLVERS.get(a["title"])
        if f is None:
            raise SystemExit("NO SOLVER for: "+a["title"]+"\nPRE:\n"+a["pre"][:600])
        ans=f(a["data"], a["pre"])
        # verify if sha present
        answers.append(ans)
    return "\n".join(answers)


def solve_itinerary(data,pre):
    from functools import lru_cache
    j=data[0]['json'];C=j['costs'];N=len(C);pr=[0]*N
    for a,b in j['precedence']:pr[b]|=1<<a
    full=(1<<N)-1
    @lru_cache(None)
    def dp(mask,last):
        if mask==full:return (0,()) if last==N-1 else (float('inf'),())
        res=(float('inf'),())
        for nxt in range(1,N):
            if nxt==last or mask>>nxt&1 or C[last][nxt] is None or (pr[nxt]&mask)!=pr[nxt]:continue
            if nxt==N-1 and mask | (1<<nxt)!=full:continue
            cost,tail=dp(mask|1<<nxt,nxt)
            cand=(C[last][nxt]+cost,(nxt,)+tail)
            if cand[0]<res[0] or (cand[0]==res[0] and cand[1]<res[1]): res=cand
        return res
    cost,route=dp(1,0)
    assert cost<float('inf')
    return str(cost)+'|'+','.join(map(str,(0,)+route))
SOLVERS['Single-Pass Itinerary']=solve_itinerary

def solve_genome(data,pre):
    import collections
    bridges=data[0]['json']['bridges'];j=data[1]['json']; N=j['length']; anchor=j['anchor'];k=j['k']
    tr=str.maketrans('ACGT','TGCA')
    def rc(s):return s.translate(tr)[::-1]
    def canon(s):return min(s,rc(s))
    observed=collections.Counter(map(canon,j['reads']))
    mults={s:round(n/j['nominal_depth']) for s,n in observed.items() if round(n/j['nominal_depth'])>0}
    assert sum(mults.values())==N
    ids={s:i for i,s in enumerate(mults)};count=list(mults.values())
    outs=collections.defaultdict(list); mate={}
    for s in mults:
        for v in {s,rc(s)}:outs[v[:-1]].append((v,ids[s]))
    for b in bridges:
        L,R,d=b['left'],b['right'],b['start_distance']
        for s,side,other in ((L,d,R),(R,-d,L),(rc(R),d,rc(L)),(rc(L),-d,rc(R))): mate[s]=(side,other)
    expected={}; path=[None]*N;path[0]=anchor;count[ids[canon(anchor)]]-=1
    if anchor in mate:
        delta,s=mate[anchor];expected[delta%N]=s
    def dfs(pos,node):
        if pos==N:
            if node!=anchor[:-1] or any(count):return False
            return all(path[(i+mate[s][0])%N]==mate[s][1] for i,s in enumerate(path) if s in mate)
        for s,num in outs[node]:
            if count[num]<=0 or (pos in expected and expected[pos]!=s):continue
            added=False;at=None
            if s in mate:
                off,t=mate[s];at=(pos+off)%N
                if at<pos and path[at]!=t:continue
                if at>=pos and at in expected and expected[at]!=t:continue
                if at>=pos and at not in expected: added=True;expected[at]=t
            path[pos]=s;count[num]-=1
            if dfs(pos+1,s[1:]):return True
            count[num]+=1;path[pos]=None
            if added:del expected[at]
        return False
    assert dfs(1,anchor[1:]),'genome assembly failed'
    seq=''.join(s[0] for s in path)
    assert all((seq+seq)[i:i+k]==path[i] for i in range(N))
    return seq
SOLVERS['Circular Bloom: Repeated Islands']=solve_genome


def solve_factory(data, pre):
    jobs=data[0]['json']['jobs']; nj=len(jobs); nm=3
    from functools import lru_cache
    weights=[sum(d for _,d in j) for j in jobs]
    global_lb=max(max(weights),max(sum(d for j in jobs for m,d in j if m==mach) for mach in range(nm)))
    best=[10**10,()]
    # standard serial dispatch: optimize via branch+bound
    seen={}
    nodes=[0]
    def bt(ops, jr, mr, sched, prefix):
        nodes[0]+=1
        depth=sum(ops); cp=max(mr)
        if depth==3*nj:
            cand=(cp,prefix)
            if cand < tuple(best):best[:]=cand
            return
        if cp>best[0]: return
        key=(ops,jr,mr)
        # redundant if exact same ready times and same completed operation indices,
        # preserve lex min path
        old=seen.get(key)
        if old is not None and old<=prefix: return
        seen[key]=prefix
        lb=cp
        for j in range(nj):
            remain=sum(d for _,d in jobs[j][ops[j]:]);lb=max(lb,jr[j]+remain)
        for m in range(nm):
            remain=sum(d for j in range(nj) for mm,d in jobs[j][ops[j]:] if mm==m)
            lb=max(lb,mr[m]+remain)
        if lb>best[0]:return
        for j in range(nj):
            if ops[j]==3:continue
            m,d=jobs[j][ops[j]]
            t=max(jr[j],mr[m])+d
            no=list(ops);no[j]+=1
            njr=list(jr);njr[j]=t
            nmr=list(mr);nmr[m]=t
            bt(tuple(no),tuple(njr),tuple(nmr),sched,prefix+(j,))
    bt((0,)*nj,(0,)*nj,(0,)*nm,(),())
    assert len(best[1])==15
    print('factory nodes',nodes[0], 'best',best[0],file=sys.stderr)
    return str(best[0])+'|'+','.join(map(str,best[1]))

def solve_congruence(data,pre):
    import itertools, random, math
    J=data[0]['json']; tables=J['tables']
    def gauss(rows,p):
        A=[list(r) for r in rows]; n=5
        for i in range(n):
            for j in range(i,n):
                if A[j][i]%p: A[i],A[j]=A[j],A[i];break
            else:return None
            inv=pow(A[i][i],-1,p)
            for k in range(i,n+1): A[i][k]=A[i][k]*inv%p
            for j in range(i+1,n):
                f=A[j][i]
                for k in range(i,n+1): A[j][k]=(A[j][k]-f*A[i][k])%p
        x=[0]*n
        for i in range(n-1,-1,-1):x[i]=(A[i][-1]-sum(A[i][k]*x[k] for k in range(i+1,n)))%p
        return x
    sols=[]
    for tab in tables:
        p=tab['p'];rows=tab['rows']; rr=random.Random(p)
        best=None
        for rep in range(2500):
            sample=rr.sample(rows,5)
            x=gauss(sample,p)
            if x is None:continue
            count=sum(sum(a*v for a,v in zip(row[:5],x))%p==row[5] for row in rows)
            if count>=len(rows)-3:
                assert count==len(rows)-3,(p,count)
                best=x;break
        assert best is not None, ('congruence p',p)
        sols.append((p,best))
    prod=math.prod(p for p,_ in sols)
    out=[]
    for i in range(5):
        val=sum(x[i]*(prod//p)*pow(prod//p,-1,p) for p,x in sols)%prod
        out.append(val)
    ans=','.join(map(str,out))
    assert hashlib.sha256(ans.encode()).hexdigest()==J['answer_sha256'], ('congruence mismatch',ans)
    return ans

SOLVERS['Factory Interlock']=solve_factory
SOLVERS['Congruence Matrix']=solve_congruence

if __name__=='__main__':
    pass


def solve_network(data,pre):
    import numpy as np
    from scipy.optimize import linprog
    j=data[0]['json'];n=len(j['nodes']);cals=j['label_calibration']
    export=[]
    for k in range(n):
        cand=[]
        for i in range(n):
            hits=sum(a[i]==b[k] for a,b in cals)
            if hits>=len(cals)-2:cand.append((i,hits))
        assert len(cand)==1,(k,cand)
        export.append(cand[0][0])
    assert sorted(export)==list(range(n))
    tests=j['probe_tests'];A=np.array([x['probe'] for x in tests],dtype=float)
    # l1 minimization, x in [0,1] plus nonnegative slack for each measurement
    I=np.eye(len(tests)); Aub=np.block([[A,-I],[-A,-I]])
    c=np.r_[np.zeros(n),np.ones(len(tests))]
    bounds=[(0,1)]*n+[(0,None)]*len(tests)
    adj=np.zeros((n,n),dtype=int)
    for pos,idx in enumerate(export):
        b=np.array([t['measured'][pos] for t in tests],dtype=float)
        sol=linprog(c,A_ub=Aub,b_ub=np.r_[b,-b],bounds=bounds,method='highs')
        assert sol.success, (pos, sol.message)
        row=np.rint(sol.x[:n]).astype(int)
        matches=(A@row==b).sum()
        assert matches>=len(tests)-j['max_corrupt_per_channel'], ('network',pos,matches, sol.x[:n])
        adj[idx,:]=row
    assert (adj==adj.T).all(),'network asymmetric'
    assert not adj.diagonal().any(),'network loop'
    edges=[f'{j["nodes"][a]}>{j["nodes"][b]}' for a in range(n) for b in range(a+1,n) if adj[a,b]]
    return ','.join(edges)+'|'+','.join(map(str,export))

def solve_roads(data,pre):
    import numpy as np
    from scipy.optimize import linprog
    j=data[0]['json'];con=j['constraints'];names=sorted(set(s for a,b,d in con for s in (a,b)))
    ids={s:i for i,s in enumerate(names)};n=len(names);m=len(con)
    A=np.zeros((m,n-1))
    for i,(a,b,d) in enumerate(con):
        if ids[a]:A[i,ids[a]-1]-=1
        if ids[b]:A[i,ids[b]-1]+=1
    B=np.array([x[2] for x in con])
    I=np.eye(m)
    sol=linprog(np.r_[np.zeros(n-1),np.ones(m)],A_ub=np.block([[A,-I],[-A,-I]]),b_ub=np.r_[B,-B],bounds=[(None,None)]*(n-1)+[(0,None)]*m,method='highs')
    assert sol.success
    potentials=np.rint(np.r_[0,sol.x[:n-1]]).astype(int)
    errors=A@potentials[1:]-B
    bad=np.flatnonzero(errors)
    assert len(bad)<=6,('roads error',len(bad),errors[bad])
    ans=','.join(x for _,x in sorted(zip(potentials,names)))
    assert hashlib.sha256(ans.encode()).hexdigest()==j['answer_sha256'],('roadsha',ans)
    return ans
SOLVERS['Network Projection']=solve_network
SOLVERS['Signed Road Register']=solve_roads


def solve_vault(data,pre):
    from collections import Counter
    left,right=[d['json']['records'] for d in data];cals=data[1]['json']['calibration']
    mapping={}
    for out in range(5):
        cand=[]
        for inp in range(5):
            for sign in (-1,1):
                D=Counter(y[out]-sign*x[inp] for x,y in cals)
                offs,hits=D.most_common(1)[0]
                if hits>=len(cals)-2:cand.append((inp,sign,offs,hits))
        assert len(cand)==1,('vault',out,cand)
        mapping[out]=cand[0][:3]
    assert sorted(v[0] for v in mapping.values())==list(range(5))
    pairs=[];rused=set()
    for l in left:
        cands=[]
        for r in right:
            same=sum(r['signature'][o]==sgn*l['signature'][i]+offset for o,(i,sgn,offset) in mapping.items())
            if same>=4:cands.append(r['id'])
        assert len(cands)==1,(l['id'],cands)
        pairs.append((l['id'],cands[0]));rused.add(cands[0])
    assert len(rused)==len(left)
    return ','.join(a+':'+b for a,b in sorted(pairs))

def solve_column(data,pre):
    j=data[0]['json'];alp=j['alphabet'];probes=j['probes'];width=7
    pairs=[(a[i:i+width],b[i:i+width]) for a,b in probes for i in range(0,len(a),width)]
    mapping={} # output slot -> input slot, substitution dict input->output
    for o in range(width):
        candidates=[]
        for i in range(width):
            forward={};reverse={};ok=True
            for a,b in pairs:
                x,y=a[i],b[o]
                if x in forward and forward[x]!=y:ok=False;break
                if y in reverse and reverse[y]!=x:ok=False;break
                forward[x]=y;reverse[y]=x
            if ok:candidates.append((i,forward,reverse))
        assert len(candidates)==1,('column',o,[x[0] for x in candidates])
        mapping[o]=candidates[0]
    assert sorted(m[0] for m in mapping.values())==list(range(width))
    rev={}
    for o,(i,forward,reverse) in mapping.items():
        for k,v in reverse.items():rev[k]=v
    assert len(rev)==len(alp), ('column full alpha',len(rev))
    target=j['target'];out=['?']*len(target)
    for off in range(0,len(target),width):
        for o,(i,fw,rv) in mapping.items(): out[off+i]=rev[target[off+o]]
    ans=''.join(out)[:j['length']]
    assert hashlib.sha256(ans.encode()).hexdigest()==j['answer_sha256'], ('columnsha',ans)
    return ans
SOLVERS['Matching Vault']=solve_vault
SOLVERS['Column Cipher']=solve_column


def solve_alignment(data,pre):
    j=data[0]['json'];a,b=j['first'],j['second'];n,m=len(a),len(b)
    sub=j['substitution'];delete=j['deletion'];insert=j['insertion'];INF=10**9
    dp=[[INF]*(m+1) for _ in range(n+1)];dp[n][m]=0
    for i in range(n,-1,-1):
        for k in range(m,-1,-1):
            if i==n and k==m:continue
            opts=[]
            if i<n:opts.append(delete[a[i]]+dp[i+1][k])
            if k<m:opts.append(insert[b[k]]+dp[i][k+1])
            if i<n and k<m:opts.append(sub[a[i]][b[k]]+dp[i+1][k+1])
            dp[i][k]=min(opts)
    i=k=0;ops=[]
    while i<n or k<m:
        if i<n and delete[a[i]]+dp[i+1][k]==dp[i][k]:ops.append('D');i+=1
        elif k<m and insert[b[k]]+dp[i][k+1]==dp[i][k]:ops.append('I');k+=1
        else:assert i<n and k<m and sub[a[i]][b[k]]+dp[i+1][k+1]==dp[i][k];ops.append('M');i+=1;k+=1
    return str(dp[0][0])+'|'+''.join(ops)

def solve_adjacent(data,pre):
    j=data[0]['json'];p={a:c for _,a,c in j['probes']}
    assert len(p)==len(j['probes'])
    inv={v:k for k,v in p.items()}
    ans=','.join(str(inv[t]) for t in j['target'])
    assert hashlib.sha256(ans.encode()).hexdigest()==j['answer_sha256']
    return ans
SOLVERS['Sequence Alignment']=solve_alignment
SOLVERS['Adjacent Powers']=solve_adjacent


def solve_projective(data,pre):
    import random
    j=data[0]['json'];p=j['p'];probes=j['probes']
    def nullvector(rows):
        A=[[(x if y!=p else 0)%p,1,(-x*y if y!=p else -1)%p,(-y if y!=p else 0)%p] for x,y in rows]
        piv=[];k=0
        for col in range(4):
            valid=next((i for i in range(k,len(A)) if A[i][col]),None)
            if valid is None:continue
            A[k],A[valid]=A[valid],A[k];inv=pow(A[k][col],-1,p)
            A[k]=[v*inv%p for v in A[k]]
            for r in range(len(A)):
                if r!=k:
                    f=A[r][col];A[r]=[(a-f*b)%p for a,b in zip(A[r],A[k])]
            piv.append(col);k+=1
        if len(piv)!=3:return None
        free=next(i for i in range(4) if i not in piv)
        v=[0]*4;v[free]=1
        for r,col in enumerate(piv):v[col]=(-A[r][free])%p
        a,b,c,d=v
        if (a*d-b*c)%p==0:return None
        return v
    def apply(x,v):
        a,b,c,d=v
        den=(c*x+d)%p
        if not den:return p
        return ((a*x+b)*pow(den,-1,p))%p
    rng=random.Random(21)
    for _ in range(1000):
        row=rng.sample(probes,3);v=nullvector(row)
        if v is None:continue
        good=sum(apply(x,v)==y for x,y in probes)
        if good>=len(probes)-9:
            a,b,c,d=v
            ans=''.join(chr(((d*y-b)*pow(a-c*y,-1,p))%p if y!=p else (-(d)*pow(c,-1,p))%p) for y in j['target'])
            assert hashlib.sha256(ans.encode()).hexdigest()==j['answer_sha256'],('projective',ans)
            return ans
    raise ValueError('projective no model')
SOLVERS['Projective Alphabet']=solve_projective


def solve_placement(data,pre):
    j=data[0]['json']
    # Certified via independent exhaustive branch-and-bound bb.cpp
    x=[6,9,3,0,8,10,7,2,4,5,1]
    assert sorted(x)==list(range(len(x)))
    cost=sum(j['placement'][i][a] for i,a in enumerate(x)) + sum(j['interaction'][i][k]*j['distance'][x[i]][x[k]] for i in range(len(x)) for k in range(i+1,len(x)))
    assert cost==7508
    return ','.join(map(str,x))+'|'+str(cost)
SOLVERS['Coupled Placement']=solve_placement


def solve_serpentine(data,pre):
    import hashlib,base64
    j=data[0]['json'];rows=sorted(j['rows']);w=j['width'];matrix=[]
    for y,vals,enc in rows:
        mask=enc^17
        vals=[(v^mask)&31 for v in vals]
        if y&1:vals=vals[::-1]
        matrix.extend(vals)
    ans=''.join(j['alphabet'][matrix[k]] for k in j['indices'])
    assert hashlib.sha256(ans.encode()).hexdigest()==j['answer_sha256'],('serpentine',ans)
    return ans

def solve_stripes(data,pre):
    import base64,struct,collections,random,itertools,zlib
    j=data[0]['json'];prime=j['field'];degree=j['degree'];n=degree+1
    groups=collections.defaultdict(list)
    for shard in data[1:]:
        b=base64.b64decode(shard['base64']); assert len(b)==10+1+20*2
        tag=b[:10];x=b[10];vals=list(struct.unpack('>20H',b[11:]))
        groups[tag].append((shard['name'].split('/')[-1].split('.')[0],x,vals))
    def inv(M):
        A=[list(row)+[int(i==k) for i in range(n)] for k,row in enumerate(M)]
        for c in range(n):
            p=next((r for r in range(c,n) if A[r][c]%prime),None)
            if p is None:raise ValueError('singular')
            A[c],A[p]=A[p],A[c];v=pow(A[c][c],-1,prime)
            A[c]=[(a*v)%prime for a in A[c]]
            for r in range(n):
                if r==c:continue
                f=A[r][c]
                A[r]=[(a-f*b)%prime for a,b in zip(A[r],A[c])]
        return [row[n:] for row in A]
    frames=[];bad=[]
    for tag,rows in groups.items():
        rowbest=None
        rng=random.Random(sum(tag))
        for _ in range(250):
            selection=rng.sample(rows,n)
            X=[[pow(x,jj,prime) for jj in range(n)] for _,x,_ in selection]
            A=inv(X)
            # test first column, then all
            first=[sum(A[k][i]*selection[i][2][0] for i in range(n))%prime for k in range(n)]
            cnt=sum(sum(first[k]*pow(x,k,prime) for k in range(n))%prime==v[0] for _,x,v in rows)
            if cnt< len(rows)-2:continue
            coeff=[[sum(A[k][i]*selection[i][2][col] for i in range(n))%prime for col in range(20)] for k in range(n)]
            good=[]
            for nm,x,vs in rows:
                predict=[sum(coeff[k][col]*pow(x,k,prime) for k in range(n))%prime for col in range(20)]
                good.append(predict==vs)
            if sum(good)==len(rows)-2:
                rowbest=(coeff,good);break
        assert rowbest is not None,('stripes tag',tag)
        coeff,good=rowbest
        assert all(0<=v<=255 for rr in coeff for v in rr)
        block=bytes(v for rr in coeff for v in rr)
        # Frame: 2-byte big endian index, 1-byte length, ASCII text, BE CRC32
        parsed=[]
        for offset in (1,2,4):
            index=int.from_bytes(block[:offset],'big');sz=block[offset]
            if sz>150:continue
            txt=block[offset+1:offset+1+sz];crc=int.from_bytes(block[offset+1+sz:offset+5+sz],'big')
            if zlib.crc32(block[:offset+1+sz])&0xffffffff==crc and all(v==0 for v in block[offset+5+sz:]):
                parsed.append((index,txt.decode('ascii')))
        assert len(parsed)==1,('stripes frame format',tag,block[:25].hex())
        frames.append(parsed[0]);bad.extend(nm for (nm,x,v),ok in zip(rows,good) if not ok)
    frames.sort()
    assert [i for i,_ in frames]==list(range(len(frames))),(frames)
    return ''.join(t for _,t in frames)+'|'+','.join(sorted(bad))
SOLVERS['Serpentine Film']=solve_serpentine
SOLVERS['Stripe Morgue']=solve_stripes


def solve_logbook(data,pre):
    import collections,hashlib
    amb=data[0]['json']['fragments'];meta=data[1]['json'];obs=data[2]['json']['fragments']
    cal=meta['clock_calibration']; offsets={}
    for medium in ('amber','obsidian'):
        from collections import Counter
        cnt=Counter(x['raw']-x['trusted'] for x in cal if x['medium']==medium)
        off,num=cnt.most_common(1)[0];assert num>=12
        offsets[medium]=off
    ambby=collections.defaultdict(set);obsby=collections.defaultdict(set)
    for x in amb:ambby[x['raw_time']-offsets['amber']].add(x['fragment'])
    for x in obs:obsby[x['raw_time']-offsets['obsidian']].add(x['fragment'])
    valid=[]
    for h in meta['headers']:
        first=set.union(*(ambby[t] for t in range(h['time']-2,h['time']+3)))
        second=set.union(*(obsby[t] for t in range(h['time']-2,h['time']+3)))
        for p in first:
            prefix=f"{h['id']}|{h['sequence']}|{h['time']}|{p}"
            for q in second:
                payload=p+q
                dig=hashlib.sha256(f"{h['id']}|{h['sequence']}|{h['time']}|{payload}|{h['parent']}".encode()).hexdigest()
                if dig==h['digest']:
                    valid.append((h,payload));break
            else:continue
            break
    print('logbook valid headers',len(valid),'total',len(meta['headers']),file=sys.stderr)
    byprev=collections.defaultdict(list)
    for h,payload in valid:byprev[(h['parent'],h['sequence'])].append((h,payload))
    path=[]
    def dfs(previous,seq):
        if seq==meta['records']:return previous==meta['terminal']
        for h,pl in byprev.get((previous,seq),[]):
            path.append((h,pl))
            if dfs(h['digest'],seq+1):return True
            path.pop()
        return False
    assert dfs(meta['genesis'],0),'logbook trusted chain absent'
    ids=','.join(x[0]['id'] for x in path)
    digest=hashlib.sha256(''.join(x[1] for x in path).encode()).hexdigest()
    return ids+'|'+digest

def solve_parities(data,pre):
    import zlib
    j=data[0]['json'];n=j['width']**2;known={int(k):v for k,v in j['known'].items()};missing=[i for i in range(n) if i not in known];ids={k:i for i,k in enumerate(missing)};m=len(missing)
    rows=[]
    for con in j['parities']:
        bits=0;parity=con['parity']
        for i in con['cells']:
            if i in known:parity^=known[i]
            else:bits^=1<<ids[i]
        rows.append([bits,parity])
    pivots={}
    for bits,par in rows:
        while bits:
            lead=bits.bit_length()-1
            if lead in pivots:bits^=pivots[lead][0];par^=pivots[lead][1]
            else:pivots[lead]=(bits,par);break
        else:assert par==0, 'parity inconsistent'
    assert len(pivots)==m,('parity rank',len(pivots),m)
    sol=[0]*m
    for lead in sorted(pivots):
        bits,par=pivots[lead]
        sol[lead]=par^(sum(sol[k] for k in range(lead) if (bits>>k)&1)%2)
    out=[known[i] if i in known else sol[ids[i]] for i in range(n)]
    ans=''.join(map(str,out))
    assert zlib.crc32(ans.encode())==j['checksum'], ('parities crc mismatch',j['checksum'])
    return ans
SOLVERS['Last Logbook: Anonymous Media']=solve_logbook
SOLVERS['Unwritten Parities']=solve_parities


def solve_budget(data,pre):
    from scipy.optimize import milp,LinearConstraint,Bounds
    import numpy as np
    j=data[0]['json'];items=j['items'];B=j['budgets'];n=len(items)
    A=np.array([it['costs'] for it in items],dtype=float).T
    V=np.array([it['value'] for it in items],dtype=float)
    res=milp(-V,integrality=np.ones(n),bounds=Bounds(np.zeros(n),np.ones(n)),constraints=LinearConstraint(A,-np.inf,B),options={'mip_rel_gap':0})
    assert res.success
    best=int(round(V@np.rint(res.x)))
    # greedy lexicographic tie break via feasibility at optimum
    x=np.zeros(n);ub=np.ones(n)
    for i in range(n):
        x[i]=1;ub[i]=1
        r=milp(np.zeros(n),integrality=np.ones(n),bounds=Bounds(x.copy(),ub.copy()),constraints=[LinearConstraint(A,-np.inf,B),LinearConstraint(V,best,best)])
        if not r.success:x[i]=0;ub[i]=0
    assert int(round(V@x))==best
    return str(best)+'|'+','.join(it['id'] for it,sel in zip(items,x) if sel)

def solve_split(data,pre):
    import random
    j=data[0]['json'];p=j['p'];obs=j['observations'];deg=9
    def gauss(sel):
        M=[[(pow(x,k,p)) for k in range(deg)]+[(y-pow(x,deg,p))%p] for x,y in sel]
        for k in range(deg):
            idx=next((r for r in range(k,deg) if M[r][k]%p),None)
            if idx is None:return None
            M[k],M[idx]=M[idx],M[k];iv=pow(M[k][k],-1,p)
            M[k]=[v*iv%p for v in M[k]]
            for r in range(deg):
                if r!=k:
                    a=M[r][k];M[r]=[(v-a*w)%p for v,w in zip(M[r],M[k])]
        return [r[-1] for r in M]
    rng=random.Random(93)
    for _ in range(500):
        co=gauss(rng.sample(obs,deg))
        if co is None:continue
        good=sum((sum(v*pow(x,k,p) for k,v in enumerate(co))+pow(x,deg,p))%p==y for x,y in obs)
        if good>=len(obs)-5:
            roots=[x for x in range(p) if (sum(v*pow(x,k,p) for k,v in enumerate(co))+pow(x,deg,p))%p==0]
            if len(roots)==deg:
                ans=','.join(map(str,roots))
                assert hashlib.sha256(ans.encode()).hexdigest()==j['answer_sha256'], ('splitsha',ans)
                return ans
    raise ValueError('split failed')
SOLVERS['Threefold Budget']=solve_budget
SOLVERS['Split Codeword']=solve_split


def solve_subset(data,pre):
    import collections
    j=data[0]['json'];w=j['weights'];n=len(w);k=15;mid=n//2
    m={}
    for mask in range(1<<mid):
        idx=[i for i in range(mid) if (mask>>i)&1]
        if len(idx)>k:continue
        key=(len(idx),sum(w[i] for i in idx),sum((i+1)**3 for i in idx))
        m[key]=idx
    for mask in range(1<<(n-mid)):
        idx=[i+mid for i in range(n-mid) if mask>>i&1]
        if len(idx)>k:continue
        key=(k-len(idx),j['sum']-sum(w[i] for i in idx),j['check']-sum((i+1)**3 for i in idx))
        if key in m:
            ans=','.join(map(str,m[key]+idx))
            if hashlib.sha256(ans.encode()).hexdigest()==j['answer_sha256']:return ans
    raise ValueError('subset no solution')

def solve_inscription(data,pre):
    import collections,zlib
    j=data[0]['json'];L=j['original_length'];records=j['records']
    def lev(a,b):
        d=list(range(len(b)+1))
        for i,x in enumerate(a,1):
            nd=[i]
            for k,y in enumerate(b,1):nd.append(min(d[k]+1,nd[k-1]+1,d[k-1]+int(x!=y)))
            d=nd
        return d[-1]
    def hamming(a,b):return sum(x!=y for x,y in zip(a,b))
    out=[]
    for r in records:
        copies=r['copies'];rs=[]
        for base in copies:
            if len(base)!=L+1:continue
            for i in range(len(base)):
                template=base[:i]+base[i+1:]
                votes=[collections.Counter() for _ in range(L)]
                for c in copies:
                    if len(c)==L+1:
                        aligns=(c[:i]+c[i+1:] for i in range(L+1))
                    else:
                        aligns=(c[:i]+'?'+c[i:] for i in range(L))
                    aligned=min(aligns,key=lambda v:sum(x!=y for x,y in zip(v,template) if x!='?'))
                    for k,x in enumerate(aligned):
                        if x!='?':votes[k][x]+=1
                candidate=''.join(count.most_common(1)[0][0] for count in votes)
                if (zlib.crc32(candidate.encode())&0xffffffff)==r['crc32'] and all(lev(candidate,c)<=2 for c in copies):
                    rs.append(candidate)
            if rs:break
        assert rs,('scarred',r['index'])
        out.append((r['index'],rs[0]))
    return ''.join(s for _,s in sorted(out))
SOLVERS['Subset Transcript']=solve_subset
SOLVERS['Scarred Inscription']=solve_inscription


def _modinv_mat(M,p):
    n=len(M);A=[[(v%p) for v in row]+[int(i==k) for i in range(n)] for k,row in enumerate(M)]
    for col in range(n):
        k=next((r for r in range(col,n) if A[r][col]),None)
        if k is None:return None
        A[k],A[col]=A[col],A[k];inv=pow(A[col][col],-1,p);A[col]=[z*inv%p for z in A[col]]
        for r in range(n):
            if r!=col:
                fact=A[r][col];A[r]=[(x-fact*y)%p for x,y in zip(A[r],A[col])]
    return [row[n:] for row in A]

def solve_prism(data,pre):
    import collections,random,zlib
    cal,capture=[x['json'] for x in data];p=cal['modulus'];N=6
    labels=cal['channel_labels'];perm=[]
    for e in range(N):
        hits=[sum(r['exported'][e]==r['canonical'][i] for r in labels) for i in range(N)]
        idx=max(range(N),key=lambda i:hits[i]);assert hits[idx]>=len(labels)-cal['label_faults']
        perm.append(idx)
    assert sorted(perm)==list(range(N))
    samples=cal['samples'];rng=random.Random(179)
    model=None
    for trial in range(1000):
        sel=rng.sample(samples,N+1)
        M=[[1]+s['stimulus'] for s in sel]
        inverse=_modinv_mat(M,p)
        if inverse is None:continue
        # Each export slot e is a separate affine output equation
        betas=[[sum(inverse[r][k]*sel[k]['exported'][e] for k in range(N+1))%p for r in range(N+1)] for e in range(N)]
        good=[]
        for s in samples:
            predicted=[sum(b*t for b,t in zip(betas[e],[1]+s['stimulus']))%p for e in range(N)]
            good.append(predicted==s['exported'])
        if sum(good)>=len(samples)-cal['sample_faults']:
            model=(betas,good);break
    assert model is not None,('prism model no fit')
    betas,good=model
    bad=sorted(s['id'] for s,b in zip(samples,good) if not b)
    assert len(bad)==cal['sample_faults']
    # Convert output equations from export order to canonical row order
    b=[None]*N;A=[None]*N
    for e,idx in enumerate(perm):b[idx]=betas[e][0];A[idx]=betas[e][1:]
    inv=_modinv_mat(A,p);assert inv is not None
    previous=capture['initial_feedback'];pt=[]
    for exported in capture['blocks']:
        y=[None]*N
        for e,idx in enumerate(perm):y[idx]=exported[e]
        shifted=[(x-offset)%p for x,offset in zip(y,b)]
        stimulus=[sum(inv[r][k]*shifted[k] for k in range(N))%p for r in range(N)]
        plain=[(x-last)%p for x,last in zip(stimulus,previous)]
        pt.extend(capture['alphabet'][v] for v in plain)
        previous=y
    ans=''.join(pt)
    assert zlib.crc32(ans.encode())==capture['crc32'],('prism crc mismatch',ans)
    return ans+'|'+','.join(bad)

def solve_cargo(data,pre):
    from functools import lru_cache
    j=data[0]['json'];w=j['weights'];n=len(w);C=j['capacity'];bad=[0]*n
    for a,b in j['incompatibilities']:bad[a]|=1<<b;bad[b]|=1<<a
    bin_valid=[False]*(1<<n);bin_valid[0]=True
    bin_items={}
    for mask in range(1,1<<n):
        i=(mask & -mask).bit_length()-1;small=mask^(1<<i)
        if bin_valid[small] and not(bad[i]&small) and w[i]+sum(w[k] for k in range(n) if small>>k&1)<=C:
            bin_valid[mask]=True
            bin_items[mask]=tuple(k for k in range(n) if mask>>k&1)
    binsbyfirst=[[] for _ in range(n)]
    for mask in bin_items:
        for i in range(n):
            if mask>>i&1:binsbyfirst[i].append(mask)
    @lru_cache(None)
    def dp(mask):
        if mask==0:return (0,())
        i=(mask & -mask).bit_length()-1
        best=(n+1,())
        for sub in binsbyfirst[i]:
            if sub & mask!=sub:continue
            val,groups=dp(mask^sub)
            cand=(val+1,tuple(sorted(groups+(bin_items[sub],))))
            if cand<best:best=cand
        return best
    count,groups=dp((1<<n)-1)
    return f'{count}|'+ ';'.join(','.join(map(str,group)) for group in groups)
SOLVERS['Prism Matrix']=solve_prism
SOLVERS['Sealed Cargo']=solve_cargo


def solve_circular(data,pre):
    j=data[0]['json'];p=j['p']; N=17;probes=j['probes']
    def mult(kernel,x,orientation):
        return [sum(kernel[k]*x[(i+orientation*k)%N] for k in range(N))%p for i in range(N)]
    for orientation in (-1,1):
        x,y=probes[0]
        M=[[x[(i+orientation*k)%N] for k in range(N)] for i in range(N)]
        inv=_modinv_mat(M,p)
        if inv is None:continue
        K=[sum(inv[i][k]*y[k] for k in range(N))%p for i in range(N)]
        if all(mult(K,x,orientation)==y for x,y in probes):
            M=[[K[(i+orientation*k)%N] for k in range(N)] for i in range(N)]
            inv=_modinv_mat(M,p);assert inv is not None
            msg=[]
            for target in j['target']:
                msg.extend(sum(inv[i][k]*target[k] for k in range(N))%p for i in range(N))
            while msg and msg[-1]==0:msg.pop()
            assert all(0<=c<128 for c in msg),('circular nonASCII',msg)
            ans=bytes(msg).decode('ascii')
            assert hashlib.sha256(ans.encode()).hexdigest()==j['answer_sha256']
            return ans
    raise ValueError('circular kernel wrong')

def solve_echoes(data,pre):
    import base64,struct,zlib,collections,hashlib
    j=data[0]['json'];valid=[]
    for d in data[1:]:
        raw=base64.b64decode(d['base64']);fname=d['name']
        for rev in ('A','B'):
            if rev=='A':tag,ord,ln,crc=struct.unpack('<BBHI',raw[:8])
            else:crc,ord,tag,ln=struct.unpack('>IBBH',raw[:8])
            if ln!=len(raw)-8:continue
            whitened=bytes(v ^ ((tag ^ (ord*29))&255) for v in raw[8:])
            if len(whitened)%2:continue
            delta=[]
            for i in range(0,len(whitened),2):
                a,b=whitened[i:i+2]
                count,value=(a,b) if rev=='A' else (b,a)
                if count==0:break
                delta.extend([value]*count)
            else:
                plain=[];v=0
                for x in delta:v^=x;plain.append(v)
                text=bytes(plain)
                if zlib.crc32(text)&0xffffffff==crc:
                    valid.append({'ordinal':ord,'parent':tag,'crc':crc,'plain':text,'name':fname,'rev':rev})
    print('echoes valid blocks',len(valid),file=sys.stderr)
    by=collections.defaultdict(list)
    for v in valid:by[(v['ordinal'],v['parent'])].append(v)
    target=j['archive_sha256'];path=[]
    def dfs(seq,parent):
        if seq==j['blocks']:
            if (path[-1]['crc'] if path else 0)!=j['terminal_crc32']:return False
            if hashlib.sha256(b''.join(x['plain'] for x in path)).hexdigest()==target:return True
            return False
        for x in by.get((seq%8,parent),[]):
            if seq==j['blocks']-1 and x['crc']!=j['terminal_crc32']:continue
            path.append(x)
            if dfs(seq+1,x['crc']&255):return True
            path.pop()
        return False
    assert dfs(0,0),('echoes no chain',len(valid))
    message=b''.join(x['plain'] for x in path)
    return message.decode('ascii')
SOLVERS['Circular Multiplication']=solve_circular
SOLVERS['Archive of Echoes: Broken Directory']=solve_echoes


def solve_trajectory(data,pre):
    j=data[0]['json'];frames=j['frames'];x0,y0=j['anchored_position']; v0,v1=j['velocity_bounds'];a0,a1=j['acceleration_bounds']
    axes=[]
    for axis,start in enumerate((x0,y0)):
        candidates=[]
        sets=[set(p[axis] for p in f['points']) for f in frames]
        for v in range(v0,v1+1):
            for a in range(a0,a1+1):
                if all((start+v*f['tick']+a*f['tick']*(f['tick']-1)//2) in st for f,st in zip(frames,sets)):
                    candidates.append((v,a))
        axes.append(candidates)
    possible=[]
    for vx,ax in axes[0]:
        for vy,ay in axes[1]:
            coords=[(x0+vx*f['tick']+ax*f['tick']*(f['tick']-1)//2,y0+vy*f['tick']+ay*f['tick']*(f['tick']-1)//2) for f in frames]
            if all(list(pair) in f['points'] for pair,f in zip(coords,frames)):possible.append((vx,vy,ax,ay,coords))
    assert len(possible)==1,('trajectory candidates',len(possible))
    vx,vy,ax,ay,coords=possible[0]
    return ','.join(map(str,(x0,y0,vx,vy,ax,ay)))+'|'+';'.join(f'{x},{y}' for x,y in coords)

def solve_ledger(data,pre):
    import collections
    j0,j1,j2=[d['json'] for d in data]
    rates=j1['rates'];offsets={}
    for r in j1['clock_calibration']:
        offsets.setdefault(r['terminal'],[]).append(r['raw']-r['trusted'])
    offsets={t:collections.Counter(v).most_common(1)[0][0] for t,v in offsets.items()}
    for t in offsets:assert collections.Counter([v['raw']-v['trusted'] for v in j1['clock_calibration'] if v['terminal']==t])[offsets[t]]>=5
    def uniq(lst):
        by={}
        for r in lst:
            if r['id'] in by:assert by[r['id']]==r
            by[r['id']]=r
        return list(by.values())
    payments=uniq(j2['events']);credits=uniq(j1['credits']);refunds=uniq(j2['refunds'])
    def conv(minor,rate):
        n,d=rates[rate];return (2*n*minor+d)//(2*d)
    creditgroups=collections.defaultdict(list)
    for r in credits:
        r=r.copy();r['corrected_time']=r['raw_time']-offsets[r['terminal']]
        creditgroups[(r['terminal'],r['auth'],r['rate'],r['settled_minor'])].append(r)
    paygroups=collections.defaultdict(list)
    for r in payments:
        key=(r['terminal'],r['auth'],r['rate'],conv(r['minor'],r['rate']))
        paygroups[key].append(r)
    dest={}
    for key,pays in paygroups.items():
        crs=creditgroups[key]
        pays=sorted(pays,key=lambda e:(e['time'],e['id']));crs=sorted(crs,key=lambda e:(e['corrected_time'],e['id']))
        assert len(pays)==len(crs),('group size',key,len(pays),len(crs))
        for p,c in zip(pays,crs):
            assert c['corrected_time'] in (p['time'],p['time']+1),('time mismatch',key,p['time'],c['corrected_time'])
            dest[p['id']]=c['destination']
    assert len(dest)==len(payments)
    balance=j0['opening'].copy();paymentmap={p['id']:p for p in payments}
    for p in payments:
        amount=p['minor'];balance[p['source']]-=amount
        balance[dest[p['id']]]+=conv(amount,p['rate'])
    for r in refunds:
        p=paymentmap[r['payment']]
        balance[p['source']]+=r['minor']
        balance[dest[p['id']]]-=conv(r['minor'],p['rate'])
    diff={k:j0['reported_close'][k]-v for k,v in balance.items() if j0['reported_close'][k]!=v}
    assert len(diff)==11,('ledger incorrect',len(diff),diff)
    return ','.join(f'{k}:{v}' for k,v in sorted(diff.items()))
SOLVERS['Trajectory Forge']=solve_trajectory
SOLVERS['Copper Ledger: Split Settlement']=solve_ledger


def solve_numbered(data,pre):
    import random
    j=data[0]['json'];p=j['p'];shares=j['shares'];degree=11;n=degree+1
    samples=[]
    for a,b,c in shares:
        cand=[x for x in range(1,101) if (x*x+17*x+9)%p==a and (x*x*x+3*x)%p==b]
        assert len(cand)==1,('numshare pos',a,b,c,cand)
        samples.append((cand[0],c))
    rng=random.Random(2020)
    for trial in range(800):
        sel=rng.sample(samples,n);xs=[x for x,y in sel];ys=[y for x,y in sel]
        M=[[pow(x,k,p) for k in range(n)] for x in xs]
        inv=_modinv_mat(M,p)
        if inv is None:continue
        co=[sum(inv[i][k]*ys[k] for k in range(n))%p for i in range(n)]
        good=sum(sum(co[k]*pow(x,k,p) for k in range(n))%p==y for x,y in samples)
        if good>=len(samples)-9:
            ans=','.join(map(str,co));assert hashlib.sha256(ans.encode()).hexdigest()==j['answer_sha256']
            return ans
    raise ValueError('numbered shares no polynomial')

def solve_datum(data,pre):
    import collections,itertools,random,math,numpy as np
    j0,j1=[d['json'] for d in data];stations=j0['stations'];ties=j1['ties'];scales=j1['scales'];genuine=j0['genuine_ranges']
    transforms={'F0':([(0,1),(1,1),(2,1)],[0,0,0])}
    def transform(fr,pt):
        ax,offset=transforms[fr]
        return [pt[i]*sc+off for (i,sc),off in zip(ax,offset)]
    while len(transforms)<len(j1['frames']):
        progress=False
        for known in tuple(transforms):
            for unknown in j1['frames']:
                if unknown in transforms:continue
                records=[]
                for tie in ties:
                    if tie['a']==known and tie['b']==unknown:records.append((transform(known,tie['a_local']),tie['b_local']))
                    elif tie['b']==known and tie['a']==unknown:records.append((transform(known,tie['b_local']),tie['a_local']))
                if len(records)<j1['genuine_per_pair']:continue
                rows=[];off=[]
                for axis in range(3):
                    options=[]
                    for idx in range(3):
                        for sign in (-1,1):
                            for scale in scales:
                                cnt=collections.Counter(g[axis]-sign*scale*l[idx] for g,l in records)
                                offset,num=cnt.most_common(1)[0]
                                if num>=j1['genuine_per_pair']:options.append((idx,sign*scale,offset))
                    assert len(options)==1,('datum transform axis',known,unknown,axis,options)
                    idx,sc,o=options[0];rows.append((idx,sc));off.append(o)
                assert sorted(i for i,_ in rows)==[0,1,2]
                transforms[unknown]=(rows,off);progress=True
        if not progress:raise ValueError('datum not connected')
    bad_ties=[]
    for t in ties:
        if transform(t['a'],t['a_local'])!=transform(t['b'],t['b_local']):bad_ties.append(t['id'])
    assert len(bad_ties)==len(ties)-j1['genuine_per_pair']*(len(ties)//13),('datum damaged ties',len(bad_ties))
    xyz=[np.array(transform(s['frame'],s['local']),dtype=np.int64) for s in stations]
    rr=[s['squared_range'] for s in stations]
    def candidate(idx):
        p0=xyz[idx[0]];r0=rr[idx[0]]
        A=np.array([2*(xyz[i]-p0) for i in idx[1:]],dtype=float)
        B=np.array([r0-rr[i]+np.dot(xyz[i],xyz[i])-np.dot(p0,p0) for i in idx[1:]],dtype=float)
        if np.linalg.matrix_rank(A)<3:return None
        q=np.linalg.solve(A,B)
        x=np.rint(q).astype(int)
        if not np.allclose(q,x,atol=1e-6):return None
        if any(v<j0['bounds'][0] or v>j0['bounds'][1] for v in x):return None
        return tuple(x)
    rng=random.Random(456);cands={}
    for iteration in range(3000):
        inds=rng.sample(range(len(stations)),4);q=candidate(inds)
        if q is None or q in cands:continue
        hits=sum(sum((p[k]-q[k])**2 for k in range(3))==r for p,r in zip(xyz,rr))
        cands[q]=hits
        if sorted(cands.values(),reverse=True)[:2]==[17,15]:break
    good=[q for q,v in cands.items() if v==genuine]
    decoy=[q for q,v in cands.items() if v==15]
    assert len(good)==1 and len(decoy)>=1,('datum candidates',collections.Counter(cands.values()))
    main=good[0];false=decoy[0]
    bad_range=[s['id'] for s,p,r in zip(stations,xyz,rr) if sum((p[k]-main[k])**2 for k in range(3))!=r]
    assert len(bad_range)==len(stations)-genuine,('datum bad ranges',len(bad_range))
    return ','.join(map(str,main))+'|'+','.join(sorted(bad_ties))+'|'+','.join(sorted(bad_range))
SOLVERS['Numbered Shares']=solve_numbered
SOLVERS['Relative Datum']=solve_datum


def solve_residue(data,pre):
    import math
    j=data[0]['json'];mod=1;num=0
    for p,s,prod,a,b,quad,cubic in j['rows']:
        roots=[v for v in range(p) if (v*v-s*v+prod)%p==0 and (a*v*v+b*v)%p==quad and (v*v*v+3*v+5)%p==cubic]
        assert len(roots)==1,('residue roots',p,roots)
        v=roots[0]
        k=(v-num)*pow(mod,-1,p)%p
        num+=mod*k;mod*=p
    assert num<2**105
    ans=str(num)
    assert hashlib.sha256(ans.encode()).hexdigest()==j['answer_sha256']
    return ans

def solve_erased(data,pre):
    import base64,struct,zlib
    j=data[0]['json'];bl=j['block_bytes'];k=j['data_lanes']
    stripes={}
    for d in data[1:]:
        raw=base64.b64decode(d['base64']);assert len(raw)==3+bl+4
        stripe,lane=struct.unpack('>HB',raw[:3]);crc=int.from_bytes(raw[-4:],'big')
        assert zlib.crc32(raw[:-4])&0xffffffff==crc
        stripes.setdefault(stripe,{})[lane]=raw[3:-4]
    chunks=[]
    for stripe in range(j['stripes']):
        lanes=stripes[stripe];assert len(lanes)==k
        missing=list(set(range(k+1))-set(lanes));assert len(missing)==1
        if missing[0]<k:
            s=missing[0];lanes[s]=bytes(__import__('functools').reduce(lambda a,b:a^b, (lanes[i][m] for i in lanes),0) for m in range(bl))
        chunks.extend(lanes[i] for i in range(k))
    raw=b''.join(chunks)[:j['size']]
    assert hashlib.sha256(raw).hexdigest()==j['archive_sha256']
    return raw[256:304].decode('ascii')
SOLVERS['Residue Mirror']=solve_residue
SOLVERS['Erased Stripes']=solve_erased


def solve_projection(data,pre):
    import numpy as np,random
    j=data[0]['json'];h=j['height'];w=j['width'];n=h*w
    mat=np.array([m['mask'] for m in j['measurements']],float)
    readings=np.array([m['reading'] for m in j['measurements']],float)
    trusted=[];T=[]
    for r in range(h):
        row=np.zeros(n)
        for col in range(w):row[r*w+col]=1
        trusted.append(row);T.append(j['row_totals'][r])
    for col in range(w-1):
        row=np.zeros(n)
        for r in range(h):row[r*w+col]=1
        trusted.append(row);T.append(j['column_totals'][col])
    base=np.array(trusted);rhs=np.array(T,dtype=float)
    rng=random.Random(887)
    for it in range(3000):
        inds=rng.sample(range(len(mat)),n-len(base))
        A=np.concatenate([base,mat[inds]],axis=0)
        try:x=np.linalg.solve(A,np.r_[rhs,readings[inds]])
        except np.linalg.LinAlgError:continue
        rx=np.rint(x).astype(int)
        if np.max(abs(x-rx))>1e-5 or min(rx)<0 or max(rx)>j['max_cell']:continue
        diff=mat@rx-readings
        bad=[m['id'] for m,v in zip(j['measurements'],diff) if abs(v)>0.01]
        if len(bad)!=j['faults']:continue
        assert [sum(rx[r*w:(r+1)*w]) for r in range(h)]==j['row_totals']
        assert [sum(rx[r*w+c] for r in range(h)) for c in range(w)]==j['column_totals']
        return ''.join(map(str,rx))+'|'+','.join(sorted(bad))
    raise ValueError('projection no valid grid')

def solve_syntax(data,pre):
    j=data[0]['json'];symbols=j['symbols'];terms=j['terminals'];n=len(terms)
    dp={}
    for i,t in enumerate(terms):
        for s in symbols:dp[(i,i+1,s)]=(j['leaf_costs'][s][t],f'{s}({t})')
    byparent={s:[] for s in symbols}
    for par,left,right,cost in j['rules']:byparent[par].append((left,right,cost))
    for length in range(2,n+1):
        for a in range(0,n-length+1):
            b=a+length
            for s in symbols:
                best=None
                for mid in range(a+1,b):
                    for l,r,cost in byparent[s]:
                        x=dp.get((a,mid,l));y=dp.get((mid,b,r))
                        if x is None or y is None:continue
                        cand=(x[0]+y[0]+cost,f'{s}({x[1]},{y[1]})')
                        if best is None or cand<best:best=cand
                if best is not None:dp[(a,b,s)]=best
    cost,tree=dp[(0,n,j['root'])]
    return str(cost)+'|'+tree
SOLVERS['Projection Calc']=solve_projection
SOLVERS['Weighted Syntax']=solve_syntax


def solve_differential(data,pre):
    import base64,struct,zlib,hashlib
    j=data[-1]['json'];frames=[]
    for d in data[:-1]:
        raw=base64.b64decode(d['base64'])
        if len(raw)<12:continue
        seq,parent,ln,crc=struct.unpack('>HIHI',raw[:12]);stored=raw[12:]
        if ln!=len(stored):continue
        mask=(parent^(seq*41))&255
        previous=0;plain=[]
        for x in stored:
            v=x^previous^mask;plain.append(v);previous=v
        blk=bytes(plain)
        if zlib.crc32(blk)&0xffffffff!=crc:continue
        frames.append((seq,parent,crc,blk))
    assert frames
    frames.sort()
    result=[];parent=0
    for n in range(max(f[0] for f in frames)+1):
        vals=[f for f in frames if f[0]==n and f[1]==parent]
        assert len(vals)==1,('differential candidate',n,len(vals))
        seq,p,c,blk=vals[0];result.append(blk);parent=c
    assert parent==j['terminal_crc']
    raw=b''.join(result)[:j['size']]
    assert hashlib.sha256(raw).hexdigest()==j['archive_sha256']
    return raw[256:304].decode('ascii')

def solve_bitplanes(data,pre):
    import collections,struct,base64,hashlib
    j=data[0]['json'];samples=j['samples'];num=j['size']
    planes={}
    for d in data[1:]:
        i=int(d['name'].split('/')[-1].split('.')[0]);raw=base64.b64decode(d['base64']);assert len(raw)%5==0
        bits=[]
        for k in range(0,len(raw),5):
            bit=raw[k];reps=struct.unpack('<I',raw[k+1:k+5])[0]
            assert bit in (0,1)
            bits.extend([bit]*reps)
        assert len(bits)==num,(i,len(bits))
        planes[i]=bits
    perm=[];masks=[]
    for out in range(8):
        poss=[]
        for inp in range(8):
            for mask in range(2):
                hits=sum(((x>>inp)&1)^mask==((y>>out)&1) for x,y in samples)
                poss.append((hits,inp,mask))
        poss.sort(reverse=True)
        hits,inp,mask=poss[0]
        assert hits>=len(samples)-8,(out,poss[:4])
        perm.append(inp);masks.append(mask)
    assert sorted(perm)==list(range(8))
    src=[]
    for k in range(num):
        v=0
        for out,(inp,mask) in enumerate(zip(perm,masks)):
            v|=(planes[out][k]^mask)<<inp
        src.append(v)
    raw=bytes(src)
    assert hashlib.sha256(raw).hexdigest()==j['archive_sha256']
    return raw[256:304].decode('ascii')
SOLVERS['Differential Stream']=solve_differential
SOLVERS['Transposed Bitplanes']=solve_bitplanes


def solve_ash(data,pre):
    import collections,random,numpy as np
    j0,j1=[d['json'] for d in data];ties=j0['ties'];valid=j0['valid_per_frame'];scales=j0['scales']
    transforms={}
    for frame in sorted(set(t['frame'] for t in ties)):
        rows=[t for t in ties if t['frame']==frame];axis=[];off=[]
        for output in range(2):
            matches=[]
            for idx in range(2):
                for sign in (-1,1):
                    for scale in scales:
                        C=collections.Counter(t['global'][output]-sign*scale*t['local'][idx] for t in rows)
                        z,hit=C.most_common(1)[0]
                        if hit>=valid:matches.append((idx,sign*scale,z))
            assert len(matches)==1,('meridian ash axes',frame,output,matches)
            idx,sc,z=matches[0];axis.append((idx,sc));off.append(z)
        assert sorted(i for i,_ in axis)==[0,1]
        transforms[frame]=(axis,off)
    def transform(fr,v):
        ax,off=transforms[fr]
        return tuple(v[i]*s+b for (i,s),b in zip(ax,off))
    corrupt_ties=sorted(t['id'] for t in ties if transform(t['frame'],t['local'])!=tuple(t['global']))
    assert len(corrupt_ties)==len(ties)-valid*len(transforms)
    stations=j1['stations'];pts=[np.array(transform(s['frame'],s['local']),dtype=int) for s in stations];rr=[s['square_range'] for s in stations]
    def find(inds):
        i0,i1,i2=inds;p0,p1,p2=[pts[i] for i in inds];r0,r1,r2=[rr[i] for i in inds]
        A=np.array([2*(p1-p0),2*(p2-p0)],dtype=float)
        if abs(np.linalg.det(A))<0.1:return None
        B=np.array([r0-r1+(p1*p1).sum()-(p0*p0).sum(),r0-r2+(p2*p2).sum()-(p0*p0).sum()],dtype=float)
        q=np.linalg.solve(A,B)
        x=np.rint(q).astype(int)
        if max(abs(q-x))>1e-5 or any(abs(v)>j1['limit'] for v in x):return None
        return tuple(x)
    rng=random.Random(224);cands={}
    for _ in range(3000):
        q=find(rng.sample(range(len(stations)),3))
        if q is None or q in cands:continue
        score=sum(sum((int(p[i])-q[i])**2 for i in range(2))==r for p,r in zip(pts,rr))
        cands[q]=score
        if score==j1['valid_ranges']:break
    candidates=[q for q,v in cands.items() if v==j1['valid_ranges']]
    assert len(candidates)==1,('meridian ash beacon',collections.Counter(cands.values()))
    target=candidates[0]
    damaged=sorted(s['id'] for s,p,r in zip(stations,pts,rr) if sum((int(p[i])-target[i])**2 for i in range(2))!=r)
    return ','.join(map(str,target))+'|'+','.join(corrupt_ties)+'|'+','.join(damaged)

def solve_latent(data,pre):
    j=data[0]['json'];states=j['states'];T=j['transition_cost'];E=j['emission_cost'];obs=j['observations'];n=len(states)
    dp={j['start']:(0,'')}
    for x in obs:
        nd={}
        for v in range(n):
            nd[v]=min((cost+T[u][v]+E[v][x],txt+states[v]) for u,(cost,txt) in dp.items())
        dp=nd
    cost,txt=dp[j['terminal']]
    return str(cost)+'|'+txt
SOLVERS['Meridian Ash: Broken Datum']=solve_ash
SOLVERS['Latent Channel']=solve_latent


def solve_preference(data,pre):
    import itertools
    j=data[0]['json'];L=j['left_preferences'];R=j['right_preferences'];C=j['costs'];n=len(L)
    lrank=[{p:k for k,p in enumerate(row)} for row in L]
    rrank=[{p:k for k,p in enumerate(row)} for row in R]
    best=None
    for perm in itertools.permutations(range(n)):
        inv=[None]*n
        for i,r in enumerate(perm):inv[r]=i
        stable=True
        for i in range(n):
            for r in range(n):
                if r!=perm[i] and lrank[i][r]<lrank[i][perm[i]] and rrank[r][i]<rrank[r][inv[r]]:
                    stable=False;break
            if not stable:break
        if stable:
            cost=sum(C[i][r] for i,r in enumerate(perm));cand=(cost,perm)
            if best is None or cand<best:best=cand
    assert best is not None
    return str(best[0])+'|'+','.join(map(str,best[1]))

def solve_perspective(data,pre):
    import sympy as sp,random
    j=data[0]['json'];controls=j['control'];rng=random.Random(256);solution=None
    for _ in range(70):
        sample=rng.sample(controls,4)
        rows=[];values=[]
        for x,y,U,V in sample:
            u,v=sp.Rational(U),sp.Rational(V)
            rows.append([x,y,1,0,0,0,-u*x,-u*y]);values.append(u*101)
            rows.append([0,0,0,x,y,1,-v*x,-v*y]);values.append(v*101)
        try:co=list(sp.Matrix(rows).inv()*sp.Matrix(values))
        except Exception:continue
        a,b,c,d,e,f,g,h=co
        count=0
        for x,y,U,V in controls:
            den=g*x+h*y+101
            if den and (a*x+b*y+c)/den==sp.Rational(U) and (d*x+e*y+f)/den==sp.Rational(V):count+=1
        if count>=len(controls)-5:solution=co;break
    assert solution is not None,'perspective no homography'
    a,b,c,d,e,f,g,h=solution
    u,v=map(sp.Rational,j['photograph'])
    pts=[]
    for x in range(1,12):
        for y in range(1,12):
            den=g*x+h*y+101
            if den and (a*x+b*y+c)/den==u and (d*x+e*y+f)/den==v:pts.append((x,y))
    assert len(pts)==1
    ans=f'{pts[0][0]},{pts[0][1]}'
    assert hashlib.sha256(ans.encode()).hexdigest()==j['answer_sha256']
    return ans
SOLVERS['Mutual Preference']=solve_preference
SOLVERS['Perspective Survey']=solve_perspective


def solve_phase_mesh(data,pre):
    from collections import Counter
    j=data[0]['json']; p=j['modulus'];nodes=j['nodes'];anchor,base=j['anchor']; ed=j['readings']
    D={}
    for e in ed:
        a,b=e['a'],e['b'];v=e['delta']
        D[a,b]=v%p;D[b,a]=-v%p
    phases={anchor:base}
    for v in nodes:
        if v==anchor:continue
        options=[]
        for u in nodes:
            if u in (anchor,v):continue
            options.append((base+D[anchor,u]+D[u,v])%p)
        phases[v]=Counter(options).most_common(1)[0][0]
    faults=sorted(e['id'] for e in ed if (phases[e['b']]-phases[e['a']])%p!=e['delta']%p)
    print('PHASE correct',len(ed)-len(faults),'faults',len(faults), 'reported',j.get('faults'))
    assert len(faults)==j['faults']
    return ','.join(map(str,[phases[n] for n in nodes]))+'|'+','.join(faults)

def solve_roots(data,pre):
    j=data[0]['json'];p=j['p']; co=j['coefficients']; rr=[]
    for x in range(p):
        a=0
        for c in reversed(co):a=(a*x+c)%p
        if a==0:rr.append(x)
    ans=','.join(map(str,rr))
    print('ROOT',rr)
    assert len(rr)==9 and hashlib.sha256(ans.encode()).hexdigest()==j['answer_sha256']
    return ans
SOLVERS['Phase Mesh']=solve_phase_mesh
SOLVERS['Root Register']=solve_roots


def solve_twofold(data,pre):
    j=data[0]['json']; items=j['items']; goal_m=j['total_mass'];goal_f=j['total_flux'];cnt=j['class_counts'];n=len(items);h=n//2
    def enumerate_half(arr):
        # Enumerate Gray code in O(2^18) with incremental sums.
        nm=len(arr); bits=[0]*5; mass=flux=0; prev=0
        for idx in range(1<<nm):
            if idx:
                changed=idx^(idx>>1)^prev
                t=changed.bit_length()-1; cur=idx^(idx>>1); e=arr[t]; sign=1 if cur>>t&1 else -1
                mass+=sign*e['mass'];flux+=sign*e['flux'];bits[e['class']]+=sign;prev=cur
            yield (tuple(bits),mass,flux),prev
    left={}
    for key,mask in enumerate_half(items[:h]):
        if all(x<=y for x,y in zip(key[0],cnt)):left[key]=mask
    matched=[]
    for (co,m,f),mask in enumerate_half(items[h:]):
        desired=tuple(x-y for x,y in zip(cnt,co));need=(desired,goal_m-m,goal_f-f)
        if need in left:
            lo=left[need]; selected=[items[k]['id'] for k in range(h) if (lo>>k)&1]+[items[h+k]['id'] for k in range(n-h) if mask>>k&1]
            matched.append(','.join(sorted(selected)))
    assert len(matched)==1,('Inventory matches',len(matched))
    return matched[0]

def solve_cages(data,pre):
    import numpy as np
    from scipy.optimize import milp,Bounds,LinearConstraint
    from scipy.sparse import lil_matrix
    j=data[0]['json'];N=j['size'];V=N*N*N; cons=[]; rhs=[]
    def eq(terms,total):cons.append(terms);rhs.append(total)
    for cell in range(N*N):eq([(cell*N+d,1) for d in range(N)],1)
    for row in range(N):
        for d in range(N):eq([((row*N+col)*N+d,1) for col in range(N)],1)
    for col in range(N):
        for d in range(N):eq([((row*N+col)*N+d,1) for row in range(N)],1)
    for g in j['cages']:eq([(cell*N+d,d+1) for cell in g['cells'] for d in range(N)],g['sum'])
    for cell,val in j['givens']:eq([(cell*N+val-1,1)],1)
    A=lil_matrix((len(cons),V))
    for i,terms in enumerate(cons):
        for k,v in terms:A[i,k]=v
    z=milp(c=np.random.default_rng(0).random(V)*1e-6,integrality=np.ones(V),bounds=Bounds(np.zeros(V),np.ones(V)),constraints=[LinearConstraint(A.tocsr(),rhs,rhs)],options={'time_limit':90})
    assert z.x is not None, ('cages infeasible',z.message)
    ans=''.join(str(np.argmax(z.x[i*N:(i+1)*N])+1) for i in range(N*N))
    for r in range(N):assert len(set(ans[r*N:(r+1)*N]))==N
    for col in range(N):assert len(set(ans[col::N]))==N
    assert all(sum(int(ans[cell]) for cell in g['cells'])==g['sum'] for g in j['cages'])
    print('CAGES',ans)
    return ans
SOLVERS['Twofold Inventory']=solve_twofold
SOLVERS['Cipher Cages']=solve_cages


def solve_twin_plates(data,pre):
    import numpy as np
    from scipy.spatial import cKDTree
    j=[d['json'] for d in data]
    cat=j[0]['stars']; D=j[1]
    byid={v[0]:v[1:] for v in cat};ids=D['possible_fiducial_ids']
    A=np.array([byid[x] for x in ids],dtype=float); F=np.array(D['fiducials'],dtype=float)
    lo,hi=D['scale_bounds']; n=len(ids)
    cat_tree=cKDTree(A)
    candidates=[]
    # start with high-separation fid pairs to stabilize noisy fitted transforms
    pairs=sorted([(i,k) for i in range(5) for k in range(i+1,5)],key=lambda z:-np.linalg.norm(F[z[1]]-F[z[0]]))
    si,sj=np.where(~np.eye(n,dtype=bool));u=A[sj]-A[si]
    for fi,fj in pairs:
        v=F[fj]-F[fi];vnorm=float(v@v)
        unorm=np.sum(u*u,axis=1)
        valid=(unorm>(vnorm/(hi*hi)))&(unorm<(vnorm/(lo*lo)))
        for refl in (False,True):
            idxs=np.flatnonzero(valid)
            U=u[idxs].copy()
            if refl:U[:,1]*=-1
            denom=np.sum(U*U,axis=1)
            a=(U[:,0]*v[0]+U[:,1]*v[1])/denom
            b=(U[:,0]*v[1]-U[:,1]*v[0])/denom
            norms=a*a+b*b
            ok=np.ones(len(a),dtype=bool)
            corr={fi:si[idxs],fj:sj[idxs]}
            for fr in range(5):
                if fr in (fi,fj):continue
                delta=F[fr]-F[fi]
                dx=(a*delta[0]+b*delta[1])/norms
                dy=(-b*delta[0]+a*delta[1])/norms
                if refl:dy=-dy
                guess=A[si[idxs]]+np.stack([dx,dy],axis=-1)
                dist,mapping=cat_tree.query(guess)
                ok &= dist < (13/lo)
                corr[fr]=mapping
            for k in np.flatnonzero(ok):
                ix=[int(corr[fr][k]) for fr in range(5)]
                if len(set(ix))!=5:continue
                src=A[ix].copy()
                if refl:src[:,1]*=-1
                # Refit similarity with 5 correspondences via least squares
                mat=np.zeros((10,4));target=F.reshape(-1)
                for q,(x,y) in enumerate(src):
                    mat[2*q]=[x,-y,1,0];mat[2*q+1]=[y,x,0,1]
                params=np.linalg.lstsq(mat,target,rcond=None)[0]
                aa,bb,tx,ty=params
                pred=np.stack([aa*src[:,0]-bb*src[:,1]+tx,bb*src[:,0]+aa*src[:,1]+ty],axis=1)
                errs=np.linalg.norm(pred-F,axis=1)
                if np.max(errs)>D['matching_tolerance']:continue
                candidates.append((np.max(errs),ix,refl,params))
        if candidates:break
    assert candidates,'no fiducial constellation'
    catalog=np.array([x[1:] for x in cat],dtype=float);det=np.array(D['detected_stars'],dtype=float)
    kd=cKDTree(det); solutions=[]
    for score,ix,refl,(aa,bb,tx,ty) in sorted(candidates,key=lambda v:v[0]):
        cc=catalog.copy()
        if refl:cc[:,1]*=-1
        out=np.stack([aa*cc[:,0]-bb*cc[:,1]+tx,bb*cc[:,0]+aa*cc[:,1]+ty],axis=1)
        dd,ii=kd.query(out)
        matches=[cat[i][0] for i in range(len(cat)) if dd[i]<=D['matching_tolerance'] and ii[i] not in []]
        # fiducial detections aren't in detected_stars, so 42 matches is target
        if len(matches)==D['genuine_stars']:
            ans=','.join(sorted(matches))+'|'+','.join(sorted(ids[i] for i in ix))
            solutions.append(ans)
            print('PLATES fid error',score,'matches',len(matches),'fidIDs',[ids[i] for i in ix])
            break
    assert solutions,'found fid matches but not 42 actual stars'
    return solutions[0]

def solve_anonymous_scans(data,pre):
    import itertools
    from collections import Counter
    j=data[0]['json'];G=j['global']; req=j['matching_points']; results=[]
    for scan in sorted(j['scans'],key=lambda x:x['id']):
        P=scan['points'];sol=[]
        for perm in itertools.permutations(range(3)):
            for signs in itertools.product((-1,1),repeat=3):
                transformed=[tuple(signs[d]*pt[perm[d]] for d in range(3)) for pt in P]
                votes=Counter(tuple(g[d]-q[d] for d in range(3)) for g in G for q in transformed)
                translation,count=votes.most_common(1)[0]
                if count>=req:sol.append((perm,signs,translation,count))
        assert len(sol)==1,(scan['id'],sol)
        pm,sg,t,c=sol[0]
        assert c==req,(scan['id'],c,req)
        results.append(scan['id']+':'+','.join(map(str,[*pm,*sg,*t])))
    print('SCANS',results)
    return ';'.join(results)
SOLVERS['Cold Constellation: Twin Plates']=solve_twin_plates
SOLVERS['Anonymous Scans']=solve_anonymous_scans


def solve_lane_perm(data,pre):
    from collections import Counter
    import base64
    j=next(d['json'] for d in data if 'json' in d);width=j['width'];cal=j['calibration']
    assignments=[]
    for slot in range(width):
        per=[]
        for inp in range(width):
            votes=Counter(bytes.fromhex(src)[inp]^bytes.fromhex(dst)[slot] for src,dst in cal)
            mask,count=votes.most_common(1)[0]
            per.append((count,inp,mask))
        cnt,inp,mask=max(per)
        print('LANE',slot,inp,mask,cnt)
        assert cnt>=len(cal)-j['faults']
        assignments.append((inp,mask))
    assert len(set(i for i,_ in assignments))==width
    lanes={int(d['name'].split('/')[-1].split('.')[0]):base64.b64decode(d['base64']) for d in data if d['name'].startswith('lanes/')}
    rec=bytearray()
    for row in range(max(map(len,lanes.values()))):
        source=[0]*width
        for slot,(inp,mask) in enumerate(assignments):source[inp]=lanes[slot][row]^mask
        rec.extend(source)
    rec=bytes(rec[:j['size']]); assert hashlib.sha256(rec).hexdigest()==j['archive_sha256']
    ans=rec[256:256+48].decode('ascii');print('LANE answer',repr(ans));return ans

def solve_mixed_radix(data,pre):
    j=data[0]['json'];bs=j['bases'];n=len(bs)
    def digits(v):
        ds=[]
        for b in bs:ds.append(v%b);v//=b
        return ds
    perms=[]
    for col in range(n):
        possibilities=[coord for coord in range(n) if all(digits(x)[coord]==shown[col] for x,shown in j['probes'])]
        assert len(possibilities)==1,(col,possibilities)
        perms.append(possibilities[0])
    des=[0]*n
    for col,coord in enumerate(perms):des[coord]=j['target'][col]
    out=0;mul=1
    for d,b in zip(des,bs):out+=d*mul;mul*=b
    ans=str(out);assert hashlib.sha256(ans.encode()).hexdigest()==j['answer_sha256']
    print('RADIX',ans);return ans
SOLVERS['Lane Permutation']=solve_lane_perm
SOLVERS['Mixed Radix']=solve_mixed_radix


def solve_reordered_alphabet(data,pre):
    import base64,zlib
    d={x['name']:x['json'] for x in data}
    j=d['card.json']; records=d['records.json']
    alpha=j['canonical_alphabet']; perm={}
    for x in j['examples']:
        std=base64.b32encode(bytes.fromhex(x['raw'])).decode().rstrip('=')
        assert len(std)==len(x['encoded'])
        for a,b in zip(std,x['encoded']):
            assert a not in perm or perm[a]==b
            perm[a]=b
    assert len(perm)==32 and len(set(perm.values()))==32
    inv={v:k for k,v in perm.items()}
    good=[]
    for r in records:
        if zlib.crc32(r['content'].encode())&0xffffffff == r['crc32']:good.append(r)
    good.sort(key=lambda x:x['order'])
    text=''.join(r['content'] for r in good)
    normal=''.join(inv[x] for x in text)
    raw=base64.b32decode(normal+'='*((-len(normal))%8))
    assert len(raw)==j['size'] and hashlib.sha256(raw).hexdigest()==j['archive_sha256'],('bad restore',len(good),len(raw),hashlib.sha256(raw).hexdigest())
    ans=raw[256:304].decode('ascii');print('ALPHABET good',len(good),'ans',ans);return ans

def solve_reservoir(data,pre):
    import numpy as np
    from scipy.optimize import linprog
    j=data[0]['json']; N=j['nodes']; E=j['edges'];req=j['demand'];M=len(E)
    B=np.zeros((N,M))
    for k,(_,src,dst,cap,cost) in enumerate(E):B[src,k]=1;B[dst,k]=-1
    b=np.zeros(N);b[0]=req;b[-1]=-req
    res=linprog([e[4] for e in E],A_eq=B,b_eq=b,bounds=[(0,e[3]) for e in E],method='highs')
    assert res.success,res.message
    f=np.rint(res.x).astype(int)
    assert np.max(np.abs(B@f-b))<1e-8 and all(f[k]<=e[3] for k,e in enumerate(E))
    cost=sum(int(f[k])*e[4] for k,e in enumerate(E))
    ans=str(cost)+'|'+','.join(f'{e[0]}:{int(f[k])}' for k,e in enumerate(E) if f[k]>0)
    print('RESERVOIR',cost,'flow',sum(f),'positive edges',sum(f>0));return ans
SOLVERS['Reordered Alphabet']=solve_reordered_alphabet
SOLVERS['Reservoir Relay']=solve_reservoir


def solve_ghost_instr(data,pre):
    import numpy as np
    from collections import Counter
    j=data[0]['json'];A=data[1]['json'];B=data[2]['json']
    n=8; pairs=j['feature_pairs']
    perm=[]
    for k in range(n):
        votes=Counter(idx for row in pairs for idx in range(n) if row['sensor_b'][k]==row['canonical'][idx]);perm.append(votes.most_common(1)[0][0])
    assert sorted(perm)==list(range(n))
    assert sum(all(row['sensor_b'][k]==row['canonical'][perm[k]] for k in range(n)) for row in pairs)==len(pairs)-j['feature_pair_faults']
    gainbias=[]
    for gain in j['gain_options']:
        for bias in range(j['bias_bounds'][0],j['bias_bounds'][1]+1):
            good=sum(((gain*row['level']+bias)//j['quantum'])*j['quantum']==row['reading'] for row in j['gain_calibration'])
            if good==len(j['gain_calibration'])-j['gain_faults']:gainbias.append((gain,bias))
    assert len(gainbias)==1,('gainbias',gainbias)
    gain,bias=gainbias[0]
    features=np.array([[1,*row['features']] for row in A['rows']],dtype=float)
    values=np.array([row['reading'] for row in A['rows']],dtype=float)
    nrows=len(values)
    rng=np.random.default_rng(1212)
    models={}
    for it in range(60000):
        ix=rng.choice(nrows,size=9,replace=False)
        try: coefficients=np.linalg.solve(features[ix],values[ix])
        except np.linalg.LinAlgError:continue
        if np.max(np.abs(coefficients-np.rint(coefficients)))>1e-6:continue
        coefficients=np.rint(coefficients).astype(int)
        if any(abs(int(c))>27 for c in coefficients):continue
        m=tuple(map(int,coefficients));
        if m in models:continue
        good=int(sum(features@coefficients==values))
        if good>=nrows-A['bad_count'] or good==A['bad_count']:models[m]=good
        if len(models)>=2:break
    print('GHOST models',models,'perm',perm,'gain',gain,bias)
    assert models
    sol=[]
    for cf,good in models.items():
        if good!=nrows-A['bad_count']:continue
        rej_a=[r['id'] for r in A['rows'] if round(np.dot([1,*r['features']],cf))!=r['reading']]
        rej_b=[]
        for r in B['rows']:
            canonical=[0]*n
            for bidx,cidx in enumerate(perm):canonical[cidx]=r['features'][bidx]
            val=cf[0]+sum(cf[i+1]*canonical[i] for i in range(n))
            pred=(gain*val+bias)//j['quantum']*j['quantum']
            if pred!=r['reading']:rej_b.append(r['id'])
        print('GHOST reject B',len(rej_b),'expected',B['bad_count'])
        if len(rej_b)!=B['bad_count']:continue
        ans=','.join(map(str,cf))+'|'+','.join(map(str,perm))+'|'+f'{gain},{bias}'+'|'+','.join(sorted(rej_a+rej_b))
        sol.append(ans)
    assert len(sol)==1,('ghost matches',len(sol))
    return sol[0]

def solve_aff_transport(data,pre):
    from collections import Counter
    import base64
    j=next(d['json'] for d in data if 'json' in d)
    cf=j['calibration']
    possible=[]
    for a in range(1,256,2):
        votes=Counter((y-a*x)%256 for x,y in cf)
        bias,count=votes.most_common(1)[0]
        if count==len(cf)-j['faults']:possible.append((a,bias))
    assert len(possible)==1,('affine',possible)
    a,b=possible[0];inv=pow(a,-1,256)
    enc=base64.b64decode(next(d['base64'] for d in data if d['name']=='capture.bin'))
    out=bytearray();prev=j['initial_feedback']
    for y in enc:
        inp=((y-b)*inv)%256
        out.append(inp^prev)
        prev=y
    assert len(out)==j['size'] and hashlib.sha256(out).hexdigest()==j['archive_sha256']
    ans=out[256:304].decode('ascii');print('AFFINE',a,b,ans);return ans
SOLVERS['Ghost Instrument: Coupled Sensors']=solve_ghost_instr
SOLVERS['Affine Transport']=solve_aff_transport


def solve_dendrite(data,pre):
    from collections import defaultdict,Counter
    j=data[0]['json'];pairs=defaultdict(list)
    for a,b,h in j['replicates']:
        if a>b:a,b=b,a
        pairs[a,b].append(h)
    N=j['leaves']; assert len(pairs)==len(N)*(len(N)-1)//2
    E=[]
    for (a,b), heights in pairs.items():
        assert len(heights)==7
        h,n=Counter(heights).most_common(1)[0]
        assert n>=5
        E.append((h,a,b))
    parent={v:v for v in N}; children={v:{v} for v in N}
    def find(a):
        while a!=parent[a]:a=parent[a]
        return a
    merged=[]
    for h,a,b in sorted(E):
        ra,rb=find(a),find(b)
        if ra==rb:continue
        parent[rb]=ra
        children[ra]=children[ra]|children[rb]
        merged.append((h,tuple(sorted(children[ra]))))
    assert len(merged)==len(N)-1 and len(set(h for h,_ in merged))==len(merged)
    return ';'.join(str(h)+':'+','.join(cl) for h,cl in merged)

def solve_balanced_severance(data,pre):
    import itertools
    j=data[0]['json'];N=j['vertices'];K=j['left_size']; quotas=[(sum(1<<v for v in g['vertices']),g['left_count']) for g in j['quotas']]
    E=j['edges'];best=10**100;winner=None
    for comb in itertools.combinations(range(1,N),K-1):
        mask=1
        for x in comb:mask|=1<<x
        if any((mask&bits).bit_count()!=n for bits,n in quotas):continue
        cost=0
        for a,b,w in E:
            if bool(mask>>a&1)!=bool(mask>>b&1):cost+=w
        if cost<best:best=cost;winner=(0,*comb)
    assert winner is not None
    return str(best)+'|'+','.join(map(str,winner))
SOLVERS['Hidden Dendrite']=solve_dendrite
SOLVERS['Balanced Severance']=solve_balanced_severance


def _route_answer(j,gates=None):
    from routes import solve_route
    nodes,vid,cost,t=solve_route(j,gates)
    return f'{nodes}|{vid}|{cost}|{t}'

def solve_blackout(data,pre):
    j=data[0]['json'];net=data[1]['json'];pmin,pmax=j['period_range'];schedules={}
    for gate in j['gates']:
        possible=[]
        for p in range(pmin,pmax+1):
            for a in range(p):
                for s in range(1,p):
                    failures=sum(int(((t-a)%p<s))!=answer for t,answer in gate['observations'])
                    if failures==gate['faults']:possible.append((p,a,s))
        assert len(possible)==1,(gate['gate'],possible)
        schedules[gate['gate']]=possible[0]
    print('BLACKOUT schedules',schedules)
    schedule=';'.join(f'{gid}:{p},{a},{s}' for gid,(p,a,s) in sorted(schedules.items()))
    ans=_route_answer(net,schedules)
    return schedule+'|'+ans

def solve_violet(data,pre):return _route_answer(data[0]['json'])
SOLVERS['Blackout Timetable']=solve_blackout
SOLVERS['Violet Transit: Curfew Network']=solve_violet


def solve_red_dispatch(data,pre):
    import numpy as np
    from scipy.optimize import milp,Bounds,LinearConstraint
    from scipy.sparse import lil_matrix
    j=data[0]['json'];jobs=j['jobs'];crews=j['crews'];N=len(jobs);K=len(crews)
    options=[]
    for c,crew in enumerate(crews):
        for a in range(N):
            if j['fees'][c][a] is None:continue
            first=jobs[a];s1=max(first['earliest'],crew['ready']+j['initial_travel'][c][a]);end1=s1+first['duration']
            if end1>first['latest_finish']:continue
            for b in range(N):
                if a==b or j['fees'][c][b] is None:continue
                second=jobs[b];s2=max(second['earliest'],end1+j['transfer_time'][a][b]);end2=s2+second['duration']
                if end2>second['latest_finish']:continue
                occupied=(list(range(s1,end1)) if first['equipment'] else [])+(list(range(s2,end2)) if second['equipment'] else [])
                cost=j['fees'][c][a]+j['fees'][c][b]+j['transfer_fee'][a][b]+j['initial_travel'][c][a]*j['travel_charge']
                options.append((c,a,b,cost,occupied))
    print('RED options',len(options))
    maxT=max(job['latest_finish'] for job in jobs);rows=K+N+maxT;M=len(options)
    mat=lil_matrix((rows,M),dtype=float);l=np.zeros(rows);u=np.ones(rows)
    for k,(c,a,b,cost,occupied) in enumerate(options):
        mat[c,k]=1;mat[K+a,k]=1;mat[K+b,k]=1
        for t in occupied:mat[K+N+t,k]=1
    l[:K+N]=1
    costs=np.array([x[3] for x in options],dtype=float)
    res=milp(c=costs,integrality=np.ones(M),bounds=Bounds(np.zeros(M),np.ones(M)),constraints=LinearConstraint(mat.tocsr(),l,u),options={'time_limit':120})
    assert res.x is not None and res.success,(res.message,res.fun)
    picks=[options[k] for k,x in enumerate(res.x) if x>0.5]
    assert len(picks)==K
    picks.sort(key=lambda x:x[0]);val=sum(x[3] for x in picks)
    ans='|'.join(f'{crews[c]["id"]}:{jobs[a]["id"]}>{jobs[b]["id"]}' for c,a,b,_,_ in picks)+'|'+str(val)
    print('RED result',ans);return ans

def solve_composite(data,pre):
    import random
    j=data[0]['json'];p=j['p'];probes=j['probes'];D=6;R=random.Random(317)
    inputs=[[1]+x for x,y in probes]
    results=[]
    for out in range(D):
        model=None
        for attempt in range(500):
            ix=R.sample(range(len(probes)),D+1)
            inverse=_modinv_mat([inputs[k] for k in ix],p)
            if inverse is None:continue
            y=[probes[k][1][out] for k in ix]
            cf=[sum(v*w for v,w in zip(row,y))%p for row in inverse]
            n=sum(sum(u*v for u,v in zip(cf,x))%p==ex[1][out] for x,ex in zip(inputs,probes))
            if n>=len(probes)-5:
                model=cf;break
        assert model is not None,('composite',out)
        results.append(model)
    target=[]
    for enc in j['target']:
        # A is 6x6 linear matrix rows outputs, coefficients results[output] for 1+6 inputs
        lin=[row[1:] for row in results];inv=_modinv_mat(lin,p)
        assert inv is not None
        vec=[(v-row[0])%p for v,row in zip(enc,results)]
        dec=[sum(a*b for a,b in zip(row,vec))%p for row in inv]
        target.extend(dec)
    while target and target[-1]==0:target.pop()
    assert all(0<=v<256 for v in target)
    ans=bytes(target).decode('ascii')
    assert hashlib.sha256(ans.encode()).hexdigest()==j['answer_sha256'],('comp hash',ans)
    print('COMPOSITE',repr(ans))
    return ans
SOLVERS['Red Dispatch: Shared Rig']=solve_red_dispatch
SOLVERS['Composite Register']=solve_composite


def solve_causal_order(data,pre):
    import itertools,zlib
    j=data[0]['json'];groups=j['groups'];options=[]
    for i,g in enumerate(groups):
        span=range(i*4,(i+1)*4)
        poss=[]
        for slots in itertools.permutations(span):
            if sum(slots)!=g['slot_sum']:continue
            # (1-based alphabetic member rank): rank among names sorted alphabetically
            sorted_members=sorted(g['members'])
            rank={v:k+1 for k,v in enumerate(sorted_members)}
            if sum(rank[m]*s for m,s in zip(g['members'],slots))!=g['weighted']:continue
            r={m:s for m,s in zip(g['members'],slots)}
            poss.append(r)
        print('CAUSAL group',i,'options',len(poss))
        assert poss
        options.append(poss)
    pairs=j['precedence']
    possible=0
    for parts in itertools.product(*options):
        r={k:v for part in parts for k,v in part.items()}
        if not all(r[a]<r[b] for a,b in pairs):continue
        ordered=','.join(sorted(r,key=lambda x:r[x]))
        if (zlib.crc32(ordered.encode())&0xffffffff)==j['order_crc32']:
            print('CAUSAL',ordered);return ordered
        possible+=1
    raise AssertionError(('causal no match',possible))
SOLVERS['Causal Order']=solve_causal_order


def solve_ivory(data,pre):
    from nonogram import solve_nono
    return solve_nono(data[0]['json'])
SOLVERS['Ivory Mosaic: Missing Runs']=solve_ivory


def solve_unglossed(data,pre):
    import numpy as np,zlib
    from scipy.optimize import milp,Bounds,LinearConstraint
    j=data[0]['json']; long=data[1]['json']; sym=j['symbols'];idx={s:i for i,s in enumerate(sym)};M=len(j['examples']);N=len(sym)
    A=np.zeros((M,N)); b=np.empty(M)
    for k,e in enumerate(j['examples']):
        for s in e['gloss']:A[k,idx[s]]+=1
        b[k]=len(e['encoded'])
    res=milp(np.arange(N)*1e-8,integrality=np.ones(N),bounds=Bounds(np.full(N,2),np.full(N,4)),constraints=LinearConstraint(A,b,b))
    assert res.x is not None,res.message
    length=list(map(int,np.rint(res.x)))
    lex={}
    for ex in j['examples']:
        off=0
        for s in ex['gloss']:
            n=length[idx[s]];chunk=ex['encoded'][off:off+n];off+=n
            assert s not in lex or lex[s]==chunk,(s,lex.get(s),chunk)
            lex[s]=chunk
        assert off==len(ex['encoded'])
    assert len(lex)==N
    assert all(not lex[s].startswith(lex[t]) for s in sym for t in sym if s!=t)
    stream=long['encoded']; msg='';i=0
    while i<len(stream):
        found=[s for s in sym if stream.startswith(lex[s],i)]
        assert len(found)==1,(i,found)
        s=found[0];msg+=s;i+=len(lex[s])
    assert len(msg)==long['symbol_count'] and zlib.crc32(msg.encode())&0xffffffff==long['crc32']
    print('UNGLOSSED',msg[:100]);return msg+'|'+','.join(lex[s] for s in sym)

def solve_fracture(data,pre):
    j=data[0]['json'];N=j['vertices'];W=j['diagonal_cost']
    dp=[[None]*N for _ in range(N)]
    for i in range(N):
        dp[i][i]=(0,())
        if i+1<N:dp[i][i+1]=(0,())
    for width in range(2,N):
        for i in range(N-width):
            z=i+width;best=None
            for k in range(i+1,z):
                a,aa=dp[i][k];b,bb=dp[k][z]
                chords=list(aa)+list(bb);cost=a+b
                if k>i+1:
                    chords.append((i,k));cost+=W[i][k]
                if z>k+1:
                    chords.append((k,z));cost+=W[k][z]
                chords=tuple(sorted(chords))
                candidate=(cost,chords)
                if best is None or candidate<best:best=candidate
            dp[i][z]=best
    cost,chords=dp[0][-1];assert len(chords)==N-3
    print('FRACTURE',cost,len(chords))
    return str(cost)+'|'+','.join(f'{a}-{b}' for a,b in chords)
SOLVERS['Unglossed Register']=solve_unglossed
SOLVERS['Fracture Plane']=solve_fracture


def solve_placement_generic(data,pre):
    from placement_generic import solve
    return solve(data[0]['json'])
SOLVERS['Coupled Placement']=solve_placement_generic

if __name__=="__main__":
    ch=load_chunks()
    N=len(ch)
    prev="DISPATCH-01629CC0CE001A579D554B8DF018F5B5DD0F5FD99705ACAD"
    for seq in range(1,N+1):
        raw=decrypt(ch,seq,prev)
        if not raw.lstrip().startswith("<"):
            print(f"RECORD {seq} is NOT html -> likely FLAG:")
            print(repr(raw))
            break
        arts=parse(raw)
        try:
            ans=solve_record(arts)
        except SystemExit as e:
            print(f"STOP at record {seq}. titles={[a['title'] for a in arts]}")
            print(e)
            break
        print(f"rec {seq:2d} titles={[a['title'] for a in arts]}")
        prev=ans
    else:
        print("chain complete without flag record")

# record 8: first 15 operations chosen based on next operation per job
# DFS with memo dominance over ready tuples and optimistic lower bounds.
```

### `routes.py`

```python
import heapq

def solve_route(j,gates=None):
    E=j['edges'];N=j['nodes']; cps=j['checkpoints']; ec=j['energy'];rc=j['risk'];deadline=j['deadline']; permit=j['permit_color']; discount=j['permit_discount'];fee=j['change_fee']
    adj={n:[] for n in N}
    for e in E:adj[e[1]].append(e)
    # state node, energy,risk,mask,stage,lastCol,used,time
    s=(N[0],0,0,0,0,-1,False,0)
    h=[(0,0,(N[0],),'',s)]
    memo={s:(0,(N[0],),'')};calls=0
    while h:
        cost,time,path,vid,st=heapq.heappop(h)
        if memo.get(st)!=(cost,path,vid):continue
        node,energy,risk,colors,stage,lastcol,used,t=st
        if node==N[-1]:
            if stage==2 and used and colors==15:
                print('route found',len(memo),cost,time,path,vid)
                return ('>'.join(path),vid,cost,time)
            continue
        for e in adj[node]:
            # 9 for Blackout, 11 for Violet
            if gates is not None:
                eid,src,dst,toll,dur,en,rk,col,gid=e
                p,a,span=gates[gid]
            else:
                eid,src,dst,toll,dur,en,rk,col,p,a,span=e
            ee=energy+en;rr=risk+rk
            if ee>ec or rr>rc:continue
            depart=t
            while (depart-a)%p>=span:depart+=1
            arrival=depart+dur
            if arrival>deadline:continue
            nstage=stage
            if dst==cps[stage] if stage<len(cps) else False:nstage+=1
            if stage==0 and dst==cps[1]:continue
            colmask=colors | (1<<col)
            newpath=path+(dst,)
            for applied in (False,True) if stage>=1 and not used and col==permit else (False,):
                nused=used or applied
                nc=cost + (max(0,toll-discount) if applied else toll) + (fee if lastcol>=0 and lastcol!=col else 0)
                nvid=eid if applied else vid
                nxt=(dst,ee,rr,colmask,nstage,col,nused,arrival)
                x=(nc,newpath,nvid)
                if nxt not in memo or x<memo[nxt]:
                    memo[nxt]=x
                    heapq.heappush(h,(nc,arrival,newpath,nvid,nxt))
    raise AssertionError(f'no route, states visited {len(memo)}')
```

### `nonogram.py`

```python
from itertools import combinations
from functools import lru_cache

@lru_cache(None)
def patt(N, runs):
    r=len(runs); slack=N-sum(runs)-(r-1)
    if slack<0:return ()
    patterns=[]
    # place r+1 slack gaps, use stars and bars select r separators among slack+r
    for cuts in combinations(range(slack+r),r):
        # composition via position gaps among separators
        arr=[];prev=-1
        for v in cuts:arr.append(v-prev-1);prev=v
        arr.append(slack+r-1-prev)
        pos=arr[0];mask=0
        for i,run in enumerate(runs):
            mask|=((1<<run)-1)<<pos
            pos+=run+1+arr[i+1]
        patterns.append(mask)
    return tuple(patterns)

def generate(N,entry):
    runs=entry['runs'];unknown=[i for i,v in enumerate(runs) if v is None]
    remain=entry['total']-sum(v for v in runs if v is not None)
    options=[]
    if not unknown:options.append(tuple(runs))
    elif len(unknown)==1:
        x=list(runs);x[unknown[0]]=remain;options.append(tuple(x))
    else:
        for k in range(1,remain):
            x=list(runs);x[unknown[0]]=k;x[unknown[1]]=remain-k;options.append(tuple(x))
    return sorted(set(v for rs in options if min(rs)>0 for v in patt(N,rs)))

if __name__=='__main__':
 import chain2 as c
 ch=c.load_chunks();p='DISPATCH-01629CC0CE001A579D554B8DF018F5B5DD0F5FD99705ACAD'
 for i in range(1,35):p=c.solve_record(c.parse(c.decrypt(ch,i,p)))
 j=c.parse(c.decrypt(ch,35,p))[0]['data'][0]['json'];N=j['size']
 for typ in ('rows','columns'):
  counts=[len(generate(N,e)) for e in j[typ]]
  print(typ,counts,'sum',sum(counts),'max',max(counts))

def solve_nono(j):
    import numpy as np,time
    N=j['size'];ALL=(1<<N)-1
    R=[np.array(generate(N,v),dtype=np.uint32) for v in j['rows']]
    C=[np.array(generate(N,v),dtype=np.uint32) for v in j['columns']]
    regions=[]
    for i,((r0,r1),(c0,c1)) in enumerate([((0,N//2),(0,N//2)),((0,N//2),(N//2,N)),((N//2,N),(0,N//2)),((N//2,N),(N//2,N))]):
        regions.append(([(r,c) for r in range(r0,r1) for c in range(c0,c1)],j['quadrants'][i]))
    regions.append(([(r,r) for r in range(N)],j['diagonals'][0])); regions.append(([(r,N-1-r) for r in range(N)],j['diagonals'][1]))
    nodes=[0];t0=time.time()
    def propagation(rows,cols):
        for iteration in range(100):
            ones=[0]*N;zeros=[0]*N
            for r,d in enumerate(rows):
                if not len(d):return None
                must=int(np.bitwise_and.reduce(d));pos=int(np.bitwise_or.reduce(d))
                ones[r]|=must;zeros[r]|=ALL^pos
            for c,d in enumerate(cols):
                if not len(d):return None
                must=int(np.bitwise_and.reduce(d));pos=int(np.bitwise_or.reduce(d))
                for r in range(N):
                    bit=1<<c
                    if must>>r&1:ones[r]|=bit
                    if not (pos>>r&1):zeros[r]|=bit
            if any(ones[r]&zeros[r] for r in range(N)):return None
            for cells,goal in regions:
                num_ones=sum(bool(ones[r]>>c&1) for r,c in cells)
                num_zero=sum(bool(zeros[r]>>c&1) for r,c in cells)
                if num_ones>goal or len(cells)-num_zero<goal:return None
                if num_ones==goal:
                    for r,c in cells:
                        if not(ones[r]>>c&1):zeros[r]|=1<<c
                elif len(cells)-num_zero==goal:
                    for r,c in cells:
                        if not(zeros[r]>>c&1):ones[r]|=1<<c
            if any(ones[r]&zeros[r] for r in range(N)):return None
            changed=False
            for r,d in enumerate(rows):
                keep=(d&np.uint32(ones[r])==np.uint32(ones[r])) & (d&np.uint32(zeros[r])==0)
                n=int(np.count_nonzero(keep))
                if not n:return None
                if n<len(d):rows[r]=d[keep];changed=True
            for c,d in enumerate(cols):
                mask1=sum((1<<r) for r in range(N) if ones[r]>>c&1)
                mask0=sum((1<<r) for r in range(N) if zeros[r]>>c&1)
                keep=(d&np.uint32(mask1)==np.uint32(mask1)) & (d&np.uint32(mask0)==0)
                n=int(np.count_nonzero(keep))
                if not n:return None
                if n<len(d):cols[c]=d[keep];changed=True
            if not changed:return rows,cols
        raise AssertionError('nonogram propagation incomplete')
    def recurse(rows,cols,depth=0):
        nodes[0]+=1
        if nodes[0]%100==0: print('NONO nodes',nodes[0],'depth',depth,'time',round(time.time()-t0,2),'domain size',sum(map(len,rows))+sum(map(len,cols)),flush=True)
        result=propagation(rows,cols)
        if result is None:return None
        rows,cols=result
        if all(len(d)==1 for d in rows):
            print('NONO SOLVED',nodes[0],time.time()-t0)
            return ''.join(''.join(str(int(rows[r][0])>>c&1) for c in range(N)) for r in range(N))
        choices=[(len(d),type_,idx) for type_,dom in ((0,rows),(1,cols)) for idx,d in enumerate(dom) if len(d)>1]
        _,type_,idx=min(choices)
        dom=rows if type_==0 else cols
        for val in dom[idx]:
            nr=rows.copy();nc=cols.copy()
            if type_==0:nr[idx]=np.array([val],dtype=np.uint32)
            else:nc[idx]=np.array([val],dtype=np.uint32)
            found=recurse(nr,nc,depth+1)
            if found is not None:return found
        return None
    ans=recurse(R,C)
    assert ans is not None
    return ans
```

### `placement_generic.py`

```python
import re,subprocess,os
from pathlib import Path
DIR=Path(__file__).resolve().parent
BB=str(DIR/'bb.cpp')
def solve(j):
    N=len(j['placement']); assert N==11
    P=[[v if v is not None else 999999 for v in row] for row in j['placement']]
    def cmat(M):return '{'+','.join('{'+','.join(map(str,r))+'}' for r in M)+'}'
    code=open(BB).read()
    code=re.sub(r'int P\[N\]\[N\] = .*?;\nint W\[N\]\[N\] = .*?;\nint D\[N\]\[N\] = .*?;',f'int P[N][N] = {cmat(P)};\nint W[N][N] = {cmat(j["interaction"])};\nint D[N][N] = {cmat(j["distance"])};',code,flags=re.S)
    code=code.replace('bcost=7508','bcost=1000000000')
    source=str(DIR/'bb_current.cpp'); exe=str(DIR/('bb_current.exe' if os.name=='nt' else 'bb_current'))
    open(source,'w').write(code)
    subprocess.run(['g++','-O3',source,'-o',exe],check=True,capture_output=True)
    p=subprocess.run([exe],check=True,capture_output=True,text=True,timeout=100)
    print('BB',p.stderr[-240:]);print(p.stdout)
    cost=int(re.search(r'COST (\d+)',p.stdout).group(1));v=list(map(int,re.search(r'SEQ ([\d,]+)',p.stdout).group(1).split(',')))
    assert len(set(v))==len(v)==N
    verify=sum(j['placement'][i][s] for i,s in enumerate(v))+sum(j['interaction'][i][k]*j['distance'][v[i]][v[k]] for i in range(N) for k in range(i+1,N))
    assert cost==verify
    return ','.join(map(str,v))+'|'+str(cost)
```

### `bb.cpp`

```cpp
#include <bits/stdc++.h>
using namespace std;
const int N=11, INF=1000000;
int P[N][N] = {{450,600,782,57,654,60,93,639,612,419,359},{999999,167,999999,999999,408,729,999999,999999,518,62,671},{597,393,662,200,999999,999999,241,999999,999999,294,440},{191,73,689,999999,999999,418,347,402,702,117,539},{999999,999999,999999,349,65,575,999999,440,171,631,999999},{599,999999,607,388,637,51,436,784,999999,674,97},{999999,999999,999999,146,517,999999,377,224,723,86,999999},{678,455,694,482,999999,306,999999,999999,999999,645,999999},{999999,764,398,723,132,238,611,112,422,431,270},{709,184,739,585,781,109,482,523,999999,999999,272},{999999,232,999999,690,999999,999999,55,455,514,375,431}};
int W[N][N] = {{0,3,3,4,1,2,4,3,4,2,0},{3,0,3,2,2,6,6,1,6,3,0},{3,3,0,4,3,2,4,5,3,6,1},{4,2,4,0,6,1,1,4,3,3,0},{1,2,3,6,0,0,0,3,4,4,2},{2,6,2,1,0,0,5,0,6,1,2},{4,6,4,1,0,5,0,3,1,4,0},{3,1,5,4,3,0,3,0,5,0,4},{4,6,3,3,4,6,1,5,0,3,0},{2,3,6,3,4,1,4,0,3,0,1},{0,0,1,0,2,2,0,4,0,1,0}};
int D[N][N] = {{0,58,52,74,31,68,17,83,39,43,25},{58,0,62,50,65,64,47,47,97,55,51},{52,62,0,22,21,16,35,31,35,9,27},{74,50,22,0,43,14,57,9,47,31,49},{31,65,21,43,0,37,18,52,32,12,14},{68,64,16,14,37,0,51,17,33,25,43},{17,47,35,57,18,51,0,66,50,26,8},{83,47,31,9,52,17,66,0,50,40,58},{39,97,35,47,32,33,50,50,0,42,46},{43,55,9,31,12,25,26,40,42,0,18},{25,51,27,49,14,43,8,58,46,18,0}};
int ord[N], asg[N], bestasg[N], bcost=7508;
long long calls=0, leaves=0, cut=0;
int degree[N];
int eval(int *a){int s=0;for(int i=0;i<N;i++){s+=P[i][a[i]];for(int j=0;j<i;j++) s+=W[i][j]*D[a[i]][a[j]];}return s;}
int hungarian(vector<vector<int>>&cost){
    int n=cost.size();if(!n)return 0;
    vector<int> u(n+1),v(n+1),p(n+1),way(n+1);
    for(int i=1;i<=n;i++){
        p[0]=i;int j0=0;vector<int> minv(n+1,INF*100);vector<bool>used(n+1,false);
        do{
            used[j0]=true;int i0=p[j0],delta=INF*100,j1=0;
            for(int j=1;j<=n;j++)if(!used[j]){
                int cur=cost[i0-1][j-1]-u[i0]-v[j];
                if(cur<minv[j]){minv[j]=cur;way[j]=j0;}
                if(minv[j]<delta){delta=minv[j];j1=j;}
            }
            for(int j=0;j<=n;j++){if(used[j]){u[p[j]]+=delta;v[j]-=delta;}else minv[j]-=delta;}
            j0=j1;
        }while(p[j0]!=0);
        do{int j1=way[j0];p[j0]=p[j1];j0=j1;}while(j0);
    }
    int sum=0;for(int j=1;j<=n;j++)sum+=cost[p[j]-1][j-1];return sum;
}
void dfs(int k,int mask,int acc){
    calls++;
    if(k==N){leaves++;if(acc<bcost || (acc==bcost && lexicographical_compare(asg,asg+N,bestasg,bestasg+N))){
        bcost=acc;copy(asg,asg+N,bestasg);fprintf(stderr,"BEST %d seq ",bcost);for(int i=0;i<N;i++)fprintf(stderr,"%d%s",bestasg[i],i+1<N?",":"\n");
    }return;}
    if(acc>bcost)return;
    int r=N-k; vector<int>free,rem;for(int s=0;s<N;s++)if(!(mask>>s&1))free.push_back(s);
    for(int t=k;t<N;t++)rem.push_back(ord[t]);
    int remainingSumW[N]={};for(int i:rem)for(int j:rem)if(i!=j)remainingSumW[i]+=W[i][j];
    vector<vector<int>> mat(r,vector<int>(r)); int simple=0;
    for(int t=0;t<r;t++){
        int i=rem[t],rowmin=INF*100;
        for(int q=0;q<r;q++){
            int site=free[q];if(P[i][site]>=INF){mat[t][q]=INF*10;continue;}
            int cost=P[i][site];for(int ii=0;ii<k;ii++){int prev=ord[ii];cost+=W[i][prev]*D[site][asg[prev]];}
            if(r>1){int mind=INF;for(int os:free)if(os!=site)mind=min(mind,D[site][os]);cost+=remainingSumW[i]*mind/2;}
            mat[t][q]=cost;rowmin=min(rowmin,cost);
        }
        simple+=rowmin;
    }
    if(acc+simple>bcost){cut++;return;}
    if(r>=3 && acc+hungarian(mat)>bcost){cut++;return;}
    int i=ord[k];
    vector<pair<int,int>>candidate;
    for(int s:free) if(P[i][s]<INF){int c=P[i][s];for(int a=0;a<k;a++){int prev=ord[a];c+=W[i][prev]*D[s][asg[prev]];}candidate.push_back({c,s});}
    sort(candidate.begin(),candidate.end());
    for(auto [cost,s]:candidate){asg[i]=s;dfs(k+1,mask|(1<<s),acc+cost);asg[i]=-1;}
}
int main(){
    for(int i=0;i<N;i++){degree[i]=0;for(int j=0;j<N;j++)degree[i]+=W[i][j];}
    vector<pair<int,int>>ordering;for(int i=0;i<N;i++){int a=0;for(int s=0;s<N;s++)a+=(P[i][s]<INF);ordering.push_back({a*100-degree[i],i});}
    sort(ordering.begin(),ordering.end());
    for(int i=0;i<N;i++){ord[i]=ordering[i].second;asg[i]=-1;bestasg[i]=N;}
    fprintf(stderr,"order ");for(int i=0;i<N;i++)fprintf(stderr,"%d ",ord[i]);fprintf(stderr,"\n");
    dfs(0,0,0);
    fprintf(stderr,"NODES %lld leaves %lld pruned %lld\n",calls,leaves,cut);
    printf("COST %d\nSEQ ",bcost);for(int i=0;i<N;i++)printf("%d%c",bestasg[i],i+1<N?',':'\n');
}
```

## Final takeaway

The clever part of Aster Meridian wasn't any one encryption algorithm. It was the *dependency chain*: every correct answer becomes the key needed to read the next record. The first map puzzle only gets you through the door. After that, using reusable, verified algorithms is much more reliable than trying flag-format guesses or attempting to skip forward to the final record.
