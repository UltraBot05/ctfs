import hashlib,random,time
exec(open('s8.py').read().split('pub=')[0])
d=random.randrange(n); pub=ptmul(d,G,a,p); sigs=[]
for i in range(80):
    t=b'light %03d checked'%(i+1); z=int.from_bytes(hashlib.sha512(t).digest(),'big')
    k=int.from_bytes(hashlib.sha512(d.to_bytes(66,'big')+t).digest(),'big')%n
    r=ptmul(k,G,a,p)[0]%n; s=pow(k,-1,n)*(z+r*d)%n; sigs.append((t,r,s))
src=open('s8b.py').read().split('B=2**511',1)[1]
src=src.replace("[20,25,30,35,40]","[20]")
t0=time.time()
exec('B=2**511'+src)
print('time',time.time()-t0)
