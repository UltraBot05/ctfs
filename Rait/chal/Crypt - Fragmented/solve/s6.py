from common import *
def gen_sbox():
    s=[0]*256; p=q=1
    while True:
        p=p^((p<<1)&0xff)^(0x1b if p&0x80 else 0)
        q^=q<<1; q^=q<<2; q^=q<<4; q&=0xff
        if q&0x80: q^=0x09
        x=q^((q<<1|q>>7)&0xff)^((q<<2|q>>6)&0xff)^((q<<3|q>>5)&0xff)^((q<<4|q>>4)&0xff)
        s[p]=x^0x63
        if p==1: break
    s[0]=0x63; return s
S=gen_sbox(); IS=[0]*256
for i,v in enumerate(S): IS[v]=i
assert S[0x53]==0xed
B=[[bytes.fromhex(l) for l in open(R+f'06-the-radio-that-saved-its-battery/batch-{i}.txt').read().split()] for i in (1,2,3)]
K4=[]
for pos in range(16):
    cand=[k for k in range(256) if all(eval_zero for eval_zero in [ (lambda bt: __import__('functools').reduce(lambda a,c:a^IS[c[pos]^k],bt,0)==0)(bt) for bt in B])]
    print(pos,cand); K4.append(cand[0])
RC=[1,2,4,8,16,32,64,128,27,54]
# reverse key schedule: words w[0..19]
w=[None]*20
for i in range(4): w[16+i]=K4[4*i:4*i+4]
for i in range(19,3,-1):
    t=w[i-1]
    if i%4==0:
        t=[S[t[1]],S[t[2]],S[t[3]],S[t[0]]]; t[0]^=RC[i//4-1]
    w[i-4]=[x^y for x,y in zip(w[i],t)]
key=bytes(sum(w[:4],[]))
print(key.hex(), drawer('06-the-radio-that-saved-its-battery',key))
