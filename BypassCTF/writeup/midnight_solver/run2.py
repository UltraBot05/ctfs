import sys,collections,struct,pickle,json,zlib,hashlib
msgs=pickle.load(open('msgs.pkl','rb'))
ctl=None; udp=[]
for k,b in msgs:
    if k[2]!=17: continue
    sp,dp=struct.unpack('>HH',b[:4]); d=b[8:]; udp.append((sp,dp,d))
    if d[:7]==b'SRCTRL9': ctl=json.loads(d[d.index(b'{'):])
st=collections.Counter(); streams=[]
for f in ctl['flows']:
    s=f['stream'];got={}
    for sp,dp,d in udp:
        if d[:3]!=b'SR9' or sp!=f['sport']: continue
        sid,seq,ep,ln=struct.unpack('>BHBH',d[3:9]); body=d[9:9+ln]
        if len(d)!=13+ln or zlib.crc32(d[:-4])!=int.from_bytes(d[-4:],'big'): st['badcrc']+=1; continue
        if ep!=f['epoch']: st['epoch']+=1; continue
        assert sid==s and dp==f['dport']
        i=(seq-f['first_seq'])%65536
        if i in got: st['dupsame' if got[i]==body else 'dupDIFF']+=1
        got[i]=body; st['kept']+=1
    assert sorted(got)==list(range(len(got))),(s,sorted(got))
    keys={bytes(a^b for a,b in zip(bytes.fromhex(x),bytes.fromhex(y))) for x,y in f['calibration']}
    assert len(keys)==1; key=keys.pop()
    out=b''.join(bytes(c^key[(i+j)%8] for j,c in enumerate(got[i])) for i in range(len(got)))
    ok=hashlib.sha256(out).hexdigest()==f['sha256']
    print(s,len(got),len(out),f['length'],len(f['calibration']),key.hex(),ok); streams.append(out)
print(st)
z=bytearray()
for i in range(max(map(len,streams))):
    for x in streams:
        if i<len(x): z.append(x[i])
print(len(z),ctl['compressed_bytes'],hashlib.sha256(z).hexdigest()==ctl['archive_sha256'])
inner=zlib.decompress(bytes(z)); open('inner.pcap','wb').write(inner); print(len(inner),inner[:4].hex())
