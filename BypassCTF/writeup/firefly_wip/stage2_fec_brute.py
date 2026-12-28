import numpy as np, zlib, itertools
src=open('mldp.py').read()
g={}; exec(src.split('for idx,(s,e)')[0],g)
mldp=g['mldp']; segs=g['segs']
packets=[mldp(s,e) for s,e in segs]
pk=[p for p in packets[1:] if len(p)>=58]

def ham74_decode(b):
    p1=b[0]^b[2]^b[4]^b[6]; p2=b[1]^b[2]^b[5]^b[6]; p3=b[3]^b[4]^b[5]^b[6]
    s=p1|(p2<<1)|(p3<<2); b=b[:]
    if s: b[s-1]^=1
    return [b[2],b[4],b[5],b[6]]

def nib_bits(n,order):
    bs=[(n>>i)&1 for i in (3,2,1,0)]
    return bs if order=='msb' else bs[::-1]

def decode_packet(syms, pl, ph, hiHigh, border, skip, colrev, nibpack):
    data=syms[skip:]; data=data[:len(data)//7*7]
    out=bytearray()
    for bi in range(0,len(data),7):
        block=data[bi:bi+7]
        mat=[]
        for lo,hi in block:
            a=pl[lo]; b=ph[hi]
            n = a*4+b if hiHigh else b*4+a
            mat.append(nib_bits(n,border))
        nibs=[]
        for c in range(4):
            cw=[mat[r][c] for r in range(7)]
            if colrev: cw=cw[::-1]
            nibs.append(ham74_decode(cw))
        order=[0,1,2,3] if nibpack=='f' else [2,3,0,1]
        flat=[]
        for i in order: flat+=nibs[i]
        for j in range(0,16,8): out.append(int(''.join(map(str,flat[j:j+8])),2))
    return bytes(out)

perms=list(itertools.permutations(range(4)))
best=[]
p0=pk[0]
for pl in perms:
  for ph in perms:
    for hiHigh in (True,False):
      for border in ('msb','lsb'):
        for colrev in (False,True):
          for nibpack in ('f','s'):
            for skip in (6,0):
              b=decode_packet(p0,pl,ph,hiHigh,border,skip,colrev,nibpack)
              if b[:2]==b'NR':
                best.append((pl,ph,hiHigh,border,colrev,nibpack,skip,b[:26].hex()))
print('NR-prefix configs on packet0:',len(best))
for cfg in best[:20]: print(cfg)
