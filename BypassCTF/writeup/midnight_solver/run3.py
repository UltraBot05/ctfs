import sys,collections,struct,pickle
exec(open('s1.py').read())
link,n,st,msgs=reasm(open('inner.pcap','rb').read())
print(link,n,len(msgs),st)
c=collections.Counter()
L=[]
for k,b in msgs:
    d=b[8:] if k[2]==17 else b
    sp,dp=struct.unpack('>HH',b[:4]); L.append((sp,dp,k,d))
    c[(sp,dp,d[:4])]+=1
for x,v in sorted(c.items()): print(x,v)
pickle.dump(L,open('inner.pkl','wb'))
for sp,dp,k,d in L:
    if d[:4]==b'LDC3': print(len(d),d.decode('latin1'))
    if d[:4] in (b'LDP3',b'LDA3'): print(d[:4],len(d),d[4:40].hex())
