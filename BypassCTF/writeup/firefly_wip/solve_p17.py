import struct, json, zlib
raw=open('rec9.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
cap=recs[0]['observations'][0]['json']; cal=recs[0]['observations'][1]['json']
train=cal['training']; ptags=cal['plane_tags']
tag2plane={d['tag']:d['actual_plane'] for d in ptags}
def canon(nib):  # positions1..7 -> idx0..6 : [p1,p2,d0,p4,d1,d2,d3]
    d0=(nib>>3)&1; d1=(nib>>2)&1; d2=(nib>>1)&1; d3=nib&1
    p1=d0^d1^d3; p2=d0^d2^d3; p4=d1^d2^d3
    return [p1,p2,d0,p4,d1,d2,d3]
C=[canon(n) for n,_ in train]; OBS=[o for _,o in train]
# for each exported pos e, find canonical index c and polarity p maximizing matches
score={}
for e in range(7):
    best=None
    for c in range(7):
        for p in (0,1):
            m=sum(1 for s in range(len(train)) if OBS[s][e]==(C[s][c]^p))
            if best is None or m>best[0]: best=(m,c,p)
    score[e]=best
pi=[score[e][1] for e in range(7)]; pol=[score[e][2] for e in range(7)]
assert sorted(pi)==list(range(7)), ('not bijection',pi,score)
print('pi',pi,'pol',pol,'match',[score[e][0] for e in range(7)],'/',len(train))
# decode capture
bits=cap['bits']; WC=cap['word_count']; planes=cap['planes']
chunks=[bits[k*WC:(k+1)*WC] for k in range(7)]
def hamcorr(cw):
    p=[0]+cw[:]  # 1-indexed pos1..7
    s1=p[1]^p[3]^p[5]^p[7]; s2=p[2]^p[3]^p[6]^p[7]; s4=p[4]^p[5]^p[6]^p[7]
    syn=s1+2*s2+4*s4
    if syn: p[syn]^=1
    return (p[3]<<3)|(p[5]<<2)|(p[6]<<1)|p[7]
nibs=[]
for j in range(WC):
    ex=[0]*7
    for k in range(7):
        a=tag2plane[planes[k]]; ex[a]=int(chunks[k][j])
    cw=[0]*7
    for e in range(7): cw[pi[e]]=ex[e]^pol[e]
    nibs.append(hamcorr(cw))
data=bytes((nibs[i]<<4)|nibs[i+1] for i in range(0,len(nibs),2))
msg=data[:-4]; crc=data[-4:]
ok=struct.unpack('>I',crc)[0]==(zlib.crc32(msg)&0xffffffff)
print('bytes',len(data),'CRC',ok,'msg',msg)
assert ok
ans=msg.decode('ascii')+'|'+','.join(map(str,pi))+'|'+''.join(map(str,pol))
open('ans17.txt','w').write(ans); print('ANSWER',ans)
