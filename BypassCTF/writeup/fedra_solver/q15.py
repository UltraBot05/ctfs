import json,glob,zlib,struct,hashlib,collections
j=json.load(open('p8/1_tracks.json'));x0,y0=j['anchored_position'];F=[(f['tick'],set(map(tuple,f['points']))) for f in j['frames']]
V=range(j['velocity_bounds'][0],j['velocity_bounds'][1]+1);A=range(j['acceleration_bounds'][0],j['acceleration_bounds'][1]+1)
pos=lambda x,v,a,t:x+v*t+a*t*(t-1)//2
print(len(F),j['genuine_detections'])
sols=[(vx,vy,ax,ay) for vx in V for vy in V for ax in A for ay in A if all((pos(x0,vx,ax,t),pos(y0,vy,ay,t)) in p for t,p in F)]
assert len(sols)==1,sols
vx,vy,ax,ay=sols[0]
a=f"{x0},{y0},{vx},{vy},{ax},{ay}|"+';'.join(f"{pos(x0,vx,ax,t)},{pos(y0,vy,ay,t)}" for t,_ in sorted(F))
print(a);json.dump(a,open('a15.json','w'))
c=json.load(open('p8/2_card.json'));n=c['block_bytes'];S=collections.defaultdict(dict)
for f in glob.glob('p8/2_*.bin'):
    d=open(f,'rb').read()
    if len(d)==n+7 and zlib.crc32(d[:-4])==struct.unpack('>I',d[-4:])[0]:
        s,l=struct.unpack('>HB',d[:3]);S[s][l]=d[3:-4]
    else: print('bad',f)
out=b''
for s in sorted(S):
    L=S[s];miss=[l for l in range(7) if l not in L];assert len(miss)<=1,miss
    if miss:
        v=0
        for b in L.values(): v^=int.from_bytes(b,'big')
        L[miss[0]]=v.to_bytes(n,'big')
    out+=b''.join(L[i] for i in range(6))
out=out[:c['size']];print(hashlib.sha256(out).hexdigest()==c['archive_sha256'],out[256:304])
json.dump(out[256:304].decode(),open('a16.json','w'))
