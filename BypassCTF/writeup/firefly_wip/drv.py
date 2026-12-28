import struct, zlib, hashlib, numpy as np, json, os, sys
d=open('decoded_Firefly_Radio_Silence.wav','rb').read()
ch={};off=12
while off+8<=len(d):
    cid=d[off:off+4];csz=struct.unpack('<I',d[off+4:off+8])[0]
    ch[cid]=d[off+8:off+8+csz];off+=8+csz+(csz&1)
narc=ch[b'nARC']; u16=np.frombuffer(narc,'<u2'); low=(u16&0xF).astype(np.uint8)
if len(low)%2: low=low[:-1]
by=bytes(((low[i]<<4)|low[i+1]) for i in range(0,len(low),2))
i=0;RECS=[]
while i+4<=len(by):
    Lr=struct.unpack('<I',by[i:i+4])[0]; i+=4
    if Lr==0 or i+Lr>len(by): break
    RECS.append(by[i:i+Lr]); i+=Lr
DISPATCH='DISPATCH-6BF8878E29E77858F898C3F0A5BF922B5544684FA871AB5C'
# answers grouped per layer: list of lists
LAY=json.load(open('answers_layers.json')) if os.path.exists('answers_layers.json') else []
def prev_for(seq):
    if seq==1: return DISPATCH
    return '\n'.join(LAY[seq-2])  # previous layer's answers
def decrypt(seq):
    ct=RECS[seq-1]
    ks=hashlib.shake_256(b'QB'+struct.pack('>I',seq)+prev_for(seq).encode()).digest(len(ct))
    return zlib.decompress(bytes(c^k for c,k in zip(ct,ks)))
def parse_layer(raw):
    assert raw[:4]==b'NRC4'; i=4; out=[]
    while i<len(raw):
        L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
        out.append(json.loads(raw[i:i+L])); i+=L
    assert i==len(raw); return out
if __name__=='__main__':
    seq=int(sys.argv[1])
    if seq==17:
        print('TERMINAL raw:', decrypt(17)); sys.exit()
    raw=decrypt(seq); open('rec%d.bin'%seq,'wb').write(raw)
    for r in parse_layer(raw):
        print('===',r.get('record'),'===')
        print(r.get('specification',''))
        for o in r.get('observations',[]):
            j=o.get('json')
            if isinstance(j,dict):
                print(' OBS',o['name'],'{',', '.join('%s:%s'%(k,json.dumps(v)[:80]) for k,v in j.items()),'}')
            else:
                print(' OBS',o['name'],'LIST len',len(j))
