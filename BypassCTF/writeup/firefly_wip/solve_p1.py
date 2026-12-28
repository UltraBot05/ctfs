import struct, json, zlib
raw=open('rec1.bin','rb').read()
L=struct.unpack('<I',raw[4:8])[0]; rec=json.loads(raw[8:8+L])
o=rec['observations'][0]['json']
SYM=o['symbols']
ex=[(e['gloss'],e['encoded']) for e in o['examples']]
li=rec['observations'][1]['json']

poss={s:None for s in SYM}
def splits(enc):
    r=[]
    for a in (2,3,4):
        for b in (2,3,4):
            c=len(enc)-a-b
            if 2<=c<=4: r.append((enc[:a],enc[a:a+b],enc[a+b:]))
    return r
changed=True
while changed:
    changed=False
    for g,enc in ex:
        vs=[]
        for p in splits(enc):
            ok=True
            for sym,part in zip(g,p):
                if poss[sym] is not None and part not in poss[sym]: ok=False;break
            if ok: vs.append(p)
        for i,sym in enumerate(g):
            ns=set(v[i] for v in vs)
            if poss[sym] is None:
                poss[sym]=ns; changed=True
            else:
                it=poss[sym]&ns
                if it!=poss[sym]: poss[sym]=it; changed=True

unsolved={s:v for s,v in poss.items() if v is None or len(v)!=1}
print('unsolved count',len(unsolved))
if unsolved:
    print({s:(sorted(v) if v else None) for s,v in unsolved.items()})
LEX={s:next(iter(v)) for s,v in poss.items() if v and len(v)==1}
# prefix-free check
vals=list(LEX.values())
assert len(set(vals))==len(vals),'dup lexemes'
for a in vals:
    for b in vals:
        if a!=b: assert not b.startswith(a),('prefix',a,b)
print('all',len(LEX),'lexemes solved, prefix-free OK')

# decode long inscription greedily (prefix-free -> unique)
enc=li['encoded']; inv={v:k for k,v in LEX.items()}
msg='';i=0
while i<len(enc):
    for Ln in (2,3,4):
        if enc[i:i+Ln] in inv:
            msg+=inv[enc[i:i+Ln]]; i+=Ln; break
    else:
        print('STUCK at',i,enc[i:i+6]); break
print('decoded symbol_count',len(msg),'expect',li['symbol_count'])
print('crc32',zlib.crc32(msg.encode())&0xffffffff,'expect',li['crc32'],'match',(zlib.crc32(msg.encode())&0xffffffff)==li['crc32'])
print('MESSAGE:',msg)
lexemes=','.join(LEX[s] for s in SYM)
ANSWER=msg+'|'+lexemes
print('ANSWER:',ANSWER)
open('ans1.txt','w').write(ANSWER)
