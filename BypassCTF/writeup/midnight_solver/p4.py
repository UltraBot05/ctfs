exec(open('r.py').read())
n,R,J=cur()
o=J[0];p=o['p']
def inv_map(probes):
    M=[]
    for x,y in probes:
        for i in range(17): M.append([y[(i-j)%17] for j in range(17)]+[x[i]])
    return M
g=solve_lin(inv_map(o['probes']),p)
print('consistent',g is not None)
msg=b''
for y in o['target']:
    msg+=bytes(sum(g[j]*y[(i-j)%17] for j in range(17))%p for i in range(17))
msg=msg.rstrip(b'\0');a1=msg.decode();print(hashlib.sha256(msg).hexdigest()==o['answer_sha256'])
obs={x['name']:x for x in R[1]['observations']}
card=obs['receiver-card.json']['json']
sr,P=wav(obs['pilot.wav']['base64']); d=P[:,0]-P[:,1]
bs=bursts(d); print([(a,b,b-a) for a,b in bs])
sr2,A=wav(obs['receiver.wav']['base64']); d=A[:,0]-A[:,1]
dur=[b-a for a,b in bs]; scale=[dur[i]/card['nominal_pilot_samples'][i] for i in range(2)]; sc=sum(dur)/sum(card['nominal_pilot_samples']); print(sr,scale,sc,len(d))
lo=[f/sc for f in card['low_nominal_hz']]; hi=[f/sc for f in card['high_nominal_hz']]
L=[round(v) for v in (card['nominal_pilot_samples'][0]*sc,card['nominal_pilot_samples'][1]*sc)]
al=card['alphabet']; total=6+48+7
def sym(a,b):
    seg=d[a:b]
    if len(seg)<b-a: return 0,'?'
    pl=[power(seg,f,sr) for f in lo]; ph=[power(seg,f,sr) for f in hi]
    i,j=np.argmax(pl),np.argmax(ph)
    return (pl[i]+ph[j])/(len(seg)),al[i*8+j]
def run():
  for sc_i in sorted(range(1000,1101),key=lambda v:abs(v-1045)):
    sc=sc_i/1000
    lo=[f/sc for f in card['low_nominal_hz']]; hi=[f/sc for f in card['high_nominal_hz']]
    ex=[640*sc,800*sc]
    G=globals(); G['lo'],G['hi']=lo,hi
    for first in (0,1):
      for st in range(0,1001,10):
        t=st; bad=0; out=''
        for q in range(total):
            out+=sym(round(t),round(t+ex[(q+first)%2]))[1]; t+=ex[(q+first)%2]
            if q<6 and out[q]!=card['sync'][q]: bad=1;break
        if bad or '?' in out: continue
        pay=out[6:54]; c=0
        for ch in out[54:]: c=c*32+al.index(ch)
        if c==zlib.crc32(pay.encode()): print('crc ok',sc,st,first,out); return pay
pay=run()
save(a1,pay)
