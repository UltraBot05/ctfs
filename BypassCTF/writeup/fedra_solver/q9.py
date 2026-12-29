import json,base64,zlib,hashlib
c=json.load(open('p5/1_card.json'));rec=json.load(open('p5/1_records.json'))
rec=rec if isinstance(rec,list) else rec['records']
m={}
for e in c['examples']:
    s=base64.b32encode(bytes.fromhex(e['raw'])).decode().rstrip('=')
    for a,b in zip(s,e['encoded']): assert m.setdefault(b,a)==a
print(len(m))
g={}
for r in rec:
    if zlib.crc32(r['content'].encode())==r['crc32']: assert g.setdefault(r['order'],r['content'])==r['content']
s=''.join(g[k] for k in sorted(g));missing=set(''.join(s))-set(m);assert not missing,missing
t=''.join(m[x] for x in s);d=base64.b32decode(t+'='*(-len(t)%8))
def fin(d,card,f):
    d=d[:card['size']];print(hashlib.sha256(d).hexdigest()==card['archive_sha256'])
    json.dump(d[256:304].decode(),open(f,'w'));print(d[256:304])
fin(d,c,'a9.json')
c=json.load(open('p5/2_card.json'))
raw=open('p5/2_film.ppm','rb').read()
px=raw.split(b'\n',3)[3];w,h=c['width'],c['height']
cal={s:x['nibble'] for x in c['calibration'] for s in x['samples']}
def near(v): return cal[min(cal,key=lambda s:abs(s-v))]
sy=[]
for y in range(h):
    row=[near(px[3*(y*w+x)]) for x in range(w)];k=c['row_left_shifts'][y]%w
    sy+=row[-k:]+row[:-k] if k else row
fin(bytes(sy[i]<<4|sy[i+1] for i in range(0,len(sy)-1,2)),c,'a10.json')
