import sys,json
exec(open('s3.py').read())
n=int(sys.argv[1])
prev=open('dispatch.bin').read() if n==1 else '\n'.join(json.load(open(f'a{2*n-3+k}.json')) for k in (0,1))
r=dec(n,prev)
if r[:4]!=b'PLR4': print(r)
