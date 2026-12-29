import json,base64,hashlib,zlib,struct,collections
j=json.load(open('p1/1_observations.json'));d=base64.b64decode(j['image'])
R={}
i=-1
while True:
    i=d.find(bytes.fromhex('9d5352'),i+1)
    if i<0: break
    o=i+3
    if o+23>len(d): break
    n=d[o+22]; body=d[o:o+23+n]; dg=d[o+23+n:o+39+n]; crc=d[o+39+n:o+43+n]
    if len(crc)<4: continue
    if hashlib.sha256(body).digest()[:16]==dg and zlib.crc32(body+dg)==struct.unpack('>I',crc)[0]:
        R[dg.hex()]=(struct.unpack('>H',body[:2])[0],body[6:22].hex(),body[23:])
print(len(R), j['terminal'] in R)
h=j['terminal'];out=[]
while h!='0'*32:
    s,p,pl=R[h];out.append(pl);h=p
ans=b''.join(out[::-1]).decode()
print(len(out),ans,hashlib.sha256(ans.encode()).hexdigest()==j['answer_sha256'])
json.dump(ans,open('a1.json','w'))
