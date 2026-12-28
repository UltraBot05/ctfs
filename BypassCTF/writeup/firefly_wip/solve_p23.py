import struct, json, base64, hashlib, numpy as np
raw=open('rec12.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
cf=recs[0]; card={k:v for o in cf['observations'] if isinstance(o.get('json'),dict) for k,v in o['json'].items()}
ppm=base64.b64decode([o for o in cf['observations'] if 'base64' in o][0]['base64'])
SHA=card['archive_sha256']; SIZE=card['size']; CAL=card['calibration']; SHIFTS=card['row_left_shifts']
W=card['width']; H=card['height']
# parse ppm header
assert ppm[:2]==b'P6'
# header: P6\n400 3\n255\n  -> find after third whitespace token
idx=2; toks=[]
while len(toks)<3:
    while ppm[idx] in b' \t\n\r': idx+=1
    s=idx
    while ppm[idx] not in b' \t\n\r': idx+=1
    toks.append(ppm[s:idx])
idx+=1  # single whitespace after maxval
px=np.frombuffer(ppm[idx:idx+W*H*3],dtype=np.uint8).reshape(H,W,3)
red=px[:,:,0].astype(int)
proto={}  # nibble->value
for e in CAL: proto[e['nibble']]=int(round(np.mean(e['samples'])))
pv=np.array([proto[n] for n in range(16)])
nibs=[]
for r in range(H):
    row=np.roll(red[r], SHIFTS[r])  # undo left shift = roll right
    for v in row:
        nibs.append(int(np.argmin(np.abs(pv-v))))
data=bytes((nibs[i]<<4)|nibs[i+1] for i in range(0,len(nibs),2))
arch=data[:SIZE]
print('arch len',len(arch),'sha ok',hashlib.sha256(arch).hexdigest()==SHA)
assert hashlib.sha256(arch).hexdigest()==SHA
ans=arch[256:256+48].decode('ascii'); open('ans23.txt','w').write(ans); print('ANSWER',ans)
