import struct, json, numpy as np, zlib, random
raw=open('rec5.bin','rb').read(); i=4; recs=[]
while i<len(raw):
    L=struct.unpack('<I',raw[i:i+4])[0]; i+=4
    recs.append(json.loads(raw[i:i+L])); i+=L
rk=recs[1]; ic=rk['observations'][0]['json']; sr=rk['observations'][1]['json']
trials=ic['trials']; CR=ic['coefficient_range']; BR=ic['bias_range']; F=ic['faults']
hist=sr['history_oldest_first']; samples=sr['samples']; TCRC=sr['message_crc32']
# reading = bias + sum_k coef[k]*stim[k], coef[0]=1. unknowns coef[1..8],bias (9)
# y = reading - stim[0] = sum_{k=1..8} coef[k]*stim[k] + bias
random.seed(0)
A=[]; b=[]
for stim,rd in trials:
    A.append(stim[1:9]+[1]); b.append(rd-stim[0])
A=np.array(A,float); b=np.array(b,float)
N=len(trials)
best=None
for it in range(5000):
    idx=random.sample(range(N),9)
    try: sol=np.linalg.solve(A[idx],b[idx])
    except: continue
    soli=np.round(sol).astype(int)
    if np.any(np.abs(soli[:8])>max(abs(CR[0]),abs(CR[1]))) or not (BR[0]<=soli[8]<=BR[1]): continue
    pred=A.dot(soli); cons=int(np.sum(np.abs(pred-b)<1e-6))
    if best is None or cons>best[0]: best=(cons,soli)
    if best[0]>=N-F: break
cons,sol=best
coef=[1]+list(sol[:8]); bias=int(sol[8])
print('consensus',cons,'/',N,'coef',coef,'bias',bias)
assert cons>=N-F
# invert for each rotation
def invert(outs):
    x=list(hist)
    for o in outs:
        s=sum(coef[k]*x[-k] for k in range(1,9))
        xn=o-bias-s  # coef[0]=1
        x.append(xn)
    return x[8:]
for r in range(len(samples)):
    outs=samples[r:]+samples[:r]
    msg=invert(outs)
    if all(0<=v<256 for v in msg):
        bs=bytes(msg)
        if (zlib.crc32(bs)&0xffffffff)==TCRC:
            try: m=bs.decode('ascii')
            except: continue
            print('ROTATION',r,'MESSAGE',repr(m))
            ans=m+'|'+','.join(str(c) for c in coef)+','+str(bias)
            print('ANSWER:',ans); open('ans10.txt','w').write(ans); break
