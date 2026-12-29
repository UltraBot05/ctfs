import sys,collections,struct,pickle
exec(open(sys.argv[2]).read())
link,n,st,msgs=reasm(open(sys.argv[1],'rb').read())
print(link,n,len(msgs),st)
c=collections.Counter()
for k,b in msgs:
    if k[2]==17:
        sp,dp=struct.unpack('>HH',b[:4]); d=b[8:]; c[(sp,d[:4])]+=1
        if d[:7]==b'SRCTRL9': print(sp,dp,len(d),d.decode('latin1'))
print(c.most_common(60))
pickle.dump(msgs,open('msgs.pkl','wb'))
