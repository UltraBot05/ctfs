import struct, json, zlib, itertools
raw=open('rec6.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
tg=recs[1]['observations'][0]['json']
PL=tg['partial_lengths']; MULT=tg['erased_length_multiset']; LANES=tg['lanes']
TB=tg['transmitted_bits']; WINS=tg['burst_windows']; BLENS=tg['burst_lengths']
PLEN=tg['plaintext_length']; CRC=tg['crc32']
nullchars=[c for c,v in PL.items() if v is None]
print('unknown chars',nullchars,'multiset',MULT,'Tbits',len(TB),'plen',PLEN)

def build_codes(lengths):  # lengths: dict char->len
    order=sorted(lengths, key=lambda c:(lengths[c], ord(c)))
    codes={}; code=0
    for idx,ch in enumerate(order):
        codes[ch]=format(code, '0%db'%lengths[ch])
        code+=1
        if idx+1<len(order) and lengths[order[idx+1]]>lengths[ch]:
            code<<=(lengths[order[idx+1]]-lengths[ch])
    return codes

def deinterleave(bits):
    T=len(bits); cnt=[sum(1 for p in range(T) if p%LANES==j) for j in range(LANES)]
    lanes=[];o=0
    for j in range(LANES): lanes.append(bits[o:o+cnt[j]]); o+=cnt[j]
    B=[None]*T
    for p in range(T): B[p]=lanes[p%LANES][p//LANES]
    return ''.join(B)

def decode(bits, dec):
    out=[]; cur=''
    for b in bits:
        cur+=b
        if cur in dec:
            out.append(dec[cur]); cur=''
            if len(out)>PLEN+2: return None
    if cur!='' : return None  # leftover -> but no padding; allow? require clean
    return ''.join(out)

def flips(bits, win, bl, bs):
    L=list(bits)
    for p in range(bs,bs+bl): L[p]='1' if L[p]=='0' else '0'
    return ''.join(L)

sol=None
perms=set(itertools.permutations(MULT))
for perm in perms:
    lengths=dict(PL)
    for ch,l in zip(nullchars,perm): lengths[ch]=l
    codes=build_codes(lengths)
    if len(set(codes.values()))!=len(codes): continue
    dec={v:k for k,v in codes.items()}
    w1s,w1e=WINS[0]; w2s,w2e=WINS[1]
    for bl1 in BLENS:
        for bs1 in range(w1s, w1e-bl1+1):
            b1=flips(TB,0,bl1,bs1)
            for bl2 in BLENS:
                for bs2 in range(w2s, w2e-bl2+1):
                    b2=flips(b1,1,bl2,bs2)
                    B=deinterleave(b2)
                    msg=decode(B,dec)
                    if msg and len(msg)==PLEN and (zlib.crc32(msg.encode())&0xffffffff)==CRC:
                        sol=(msg,(bs1,bl1),(bs2,bl2),lengths,perm)
                        print('SOLVED'); break
                if sol: break
            if sol: break
        if sol: break
    if sol: break
msg,(bs1,bl1),(bs2,bl2),lengths,perm=sol
print('message',msg)
bursts='%d:%d,%d:%d'%(bs1,bl1,bs2,bl2)
chlen=','.join('%s:%d'%(ch,lengths[ch]) for ch in sorted(nullchars, key=ord))
ans=msg+'|'+bursts+'|'+chlen
print('ANSWER:',ans); open('ans12.txt','w').write(ans)
