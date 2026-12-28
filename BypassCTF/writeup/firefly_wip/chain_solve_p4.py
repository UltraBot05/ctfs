import struct, json, base64, hashlib, zlib
raw=open('rec2.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
ra=recs[1]
card=ra['observations'][0]['json']
records=ra['observations'][1]['json']
STD=card['canonical_alphabet']  # ABCDEFGHIJKLMNOPQRSTUVWXYZ234567
# 1) infer permutation perm[std_char]=enc_char
perm={}
for e in card['examples']:
    rb=bytes.fromhex(e['raw'])
    std=base64.b32encode(rb).decode().rstrip('=')
    enc=e['encoded']
    assert len(std)==len(enc),(std,enc)
    for s,c in zip(std,enc):
        if s in perm: assert perm[s]==c
        else: perm[s]=c
inv={v:k for k,v in perm.items()}
print('perm size',len(perm),'inv size',len(inv))
# 2) keep CRC-valid records, dedupe by order
valid={}
for r in records:
    if zlib.crc32(r['content'].encode())&0xffffffff==r['crc32']:
        valid[r['order']]=r['content']
print('valid orders',sorted(valid))
# 3) join in number order, map to std, pad, decode
joined=''.join(valid[o] for o in sorted(valid))
stdstr=''.join(inv[c] for c in joined)
pad=(8-len(stdstr)%8)%8
stream=base64.b32decode(stdstr+'='*pad)
print('stream size',len(stream),'expect',card['size'])
print('sha256',hashlib.sha256(stream).hexdigest())
print('expect',card['archive_sha256'],'MATCH',hashlib.sha256(stream).hexdigest()==card['archive_sha256'])
ans=stream[256:256+48]
print('ANSWER bytes',repr(ans))
try:
    s=ans.decode('ascii'); print('ANSWER:',s); open('ans4.txt','w').write(s)
except Exception as ex: print('not ascii',ex)
