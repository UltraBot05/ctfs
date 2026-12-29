import sys,struct,collections,pickle
def read(data):
    m=data[:4]; e='<' if m in(b'\xd4\xc3\xb2\xa1',b'\x4d\x3c\xb2\xa1') else '>'
    link=struct.unpack(e+'I',data[20:24])[0]; o=24; out=[]
    while o<len(data):
        ts,us,cl,ol=struct.unpack(e+'IIII',data[o:o+16]); out.append(data[o+16:o+16+cl]); o+=16+cl
    return link,out
def reasm(data):
    link,pk=read(data); g=collections.defaultdict(dict); st=collections.Counter(); order=[]
    for p in pk:
        if link==1:
            et=p[12:14]
            if et!=b'\x08\x00': st['nonip '+et.hex()]+=1; continue
            ip=p[14:]
        else: ip=p
        ihl=(ip[0]&15)*4; tl,iid,ff=struct.unpack('>HHH',ip[2:8]); pr=ip[9]
        st['proto%d'%pr]+=1
        off=(ff&0x1fff)*8; mf=ff>>13&1
        if off or mf: st['frag']+=1
        k=(ip[12:16],ip[16:20],pr,iid)
        if off in g[k]:
            st['dupoff_same' if g[k][off][0]==ip[ihl:tl] else 'dupoff_DIFF']+=1
        g[k][off]=(ip[ihl:tl],mf)
    msgs=[]
    for k,f in g.items():
        buf=b'';ok=True;end=False
        for off in sorted(f):
            d,mf=f[off]
            if off!=len(buf): ok=False;st['gap/overlap']+=1;break
            buf+=d; end=not mf
        if ok and end: msgs.append((k,buf))
        else: st['incomplete']+=1
    return link,len(pk),st,msgs
