import struct,zlib,hashlib,json,collections,os,sys
a=open('archive.bin','rb').read()
def blocks():
    B=collections.defaultdict(dict)
    for x in range(0,len(a),512):
        if a[x:x+4]!=b'PLX4': continue
        s,p,n,sz=struct.unpack('>HHHH',a[x+4:x+12])
        r=a[x:x+12+sz]
        if zlib.crc32(r)!=struct.unpack('>I',a[x+12+sz:x+16+sz])[0]: continue
        B[s][p]=(n,a[x+12:x+12+sz])
    out={}
    for s,v in B.items():
        n=v[0][0]; assert len(v)==n and all(k in v for k in range(n)),(s,len(v),n)
        out[s]=b''.join(v[i][1] for i in range(n))
    return out
B=blocks()
def dec(seq,prev):
    c=B[seq]; k=hashlib.shake_256(b'BA'+struct.pack('>I',seq)+prev.encode()).digest(len(c))
    r=zlib.decompress((int.from_bytes(c,'big')^int.from_bytes(k,'big')).to_bytes(len(c),'big'))
    d=f'p{seq}'; os.makedirs(d,exist_ok=True)
    if r[:4]!=b'PLR4': open(d+'/raw','wb').write(r); return r
    o=4; i=0; names=[]
    while o<len(r):
        hl,fc=struct.unpack('>II',r[o:o+8]); o+=8
        h=r[o:o+hl]; o+=hl; i+=1
        open(f'{d}/h{i}.json','wb').write(h); print('=== puzzle',i,h.decode())
        for _ in range(fc):
            nl=struct.unpack('>H',r[o:o+2])[0];o+=2
            sz=struct.unpack('>I',r[o:o+4])[0];o+=4
            nm=r[o:o+nl].decode();o+=nl
            nm=os.path.basename(nm)
            open(f'{d}/{i}_{nm}','wb').write(r[o:o+sz]);o+=sz; names.append((i,nm,sz))
    print(len(names),names[:4],names[-3:])
    return r
