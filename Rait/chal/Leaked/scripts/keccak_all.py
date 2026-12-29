# Minimal Keccak-256 (Ethereum-style, pad 0x01) pure python
RC=[0x0000000000000001,0x0000000000008082,0x800000000000808A,0x8000000080008000,
0x000000000000808B,0x0000000080000001,0x8000000080008081,0x8000000000008009,
0x000000000000008A,0x0000000000000088,0x0000000080008009,0x000000008000000A,
0x000000008000808B,0x800000000000008B,0x8000000000008089,0x8000000000008003,
0x8000000000008002,0x8000000000000080,0x000000000000800A,0x800000008000000A,
0x8000000080008081,0x8000000000008080,0x0000000080000001,0x8000000080008008]
R=[[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]
M=(1<<64)-1
def rol(x,n): return ((x<<n)|(x>>(64-n)))&M
def keccak_f(S):
    for rnd in range(24):
        C=[S[x][0]^S[x][1]^S[x][2]^S[x][3]^S[x][4] for x in range(5)]
        D=[C[(x-1)%5]^rol(C[(x+1)%5],1) for x in range(5)]
        for x in range(5):
            for y in range(5): S[x][y]^=D[x]
        B=[[0]*5 for _ in range(5)]
        for x in range(5):
            for y in range(5): B[y][(2*x+3*y)%5]=rol(S[x][y],R[x][y])
        for x in range(5):
            for y in range(5): S[x][y]=B[x][y]^((~B[(x+1)%5][y])&B[(x+2)%5][y])
        S[0][0]^=RC[rnd]
    return S
def keccak256(data,rate=136,pad=0x01):
    S=[[0]*5 for _ in range(5)]
    msg=bytearray(data)
    msg.append(pad)
    while len(msg)%rate!=0: msg.append(0)
    msg[-1]^=0x80
    for off in range(0,len(msg),rate):
        block=msg[off:off+rate]
        for i in range(rate//8):
            lane=int.from_bytes(block[i*8:i*8+8],'little')
            S[i%5][i//5]^=lane
        keccak_f(S)
    out=bytearray()
    while len(out)<32:
        for y in range(5):
            for x in range(5):
                if len(out)<32: out+=S[x][y].to_bytes(8,'little')
    return bytes(out[:32])
if False:
    # test vector: keccak256("") = c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470
    print(keccak256(b"").hex())
tb=bytes.fromhex("416b07d9b02754e9cccefe9448b399971745a101760536e6265edd753fed337d")
sb=b"8ebb65"; shb=bytes.fromhex("8ebb65")
schemes={"k(p+s)":lambda w:k(w+sb),"k(s+p)":lambda w:k(sb+w),"k(p)":lambda w:k(w),
 "k(p+hex)":lambda w:k(w+shb),"k(hex+p)":lambda w:k(shb+w)}
names=list(schemes);funcs=[schemes[n] for n in names]
LIMIT=2_000_000
found=None
with open("C:/hashcat/rockyou.txt","rb") as f:
    for i,line in enumerate(f):
        if i>=LIMIT:break
        w=line.rstrip(b"\r\n")
        for n,fn in zip(names,funcs):
            if fn(w)==tb: found=(n,w);break
        if found:break
        if i%250000==0 and i: print("scanned",i,flush=True)
print(("!!! FOUND %s pw=%r"%found) if found else "no salted-keccak match (top %d)"%LIMIT,flush=True)
