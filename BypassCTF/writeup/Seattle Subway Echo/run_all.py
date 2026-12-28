# python -I run_all.py <Seattle_Subway_Echo.wav>   (needs numpy)
import sys,os,subprocess
D=os.path.dirname(os.path.abspath(__file__)); O=os.path.join(D,'out'); os.makedirs(O,exist_ok=True)
def run(f,*a):
    r=subprocess.run([sys.executable,'-I',os.path.join(D,f),*a],capture_output=True,text=True,encoding='utf-8')
    if r.returncode: sys.exit(f'{f} failed\n{r.stdout[-1500:]}\n{r.stderr}')
    print(f,'ok',flush=True)
run('s0.py',os.path.abspath(sys.argv[1]),O)   # echo removal -> out/1.bin (inner WAV)
run('chain.py',D)                             # dispatch -> out/s1.bin
for i in range(1,19): run(f's{i}.py')         # answers of stage i -> out/s{i+1}.bin
flag=open(os.path.join(O,'s19.bin'),'rb').read().decode(); assert flag.startswith('BYPASS_CTF{') and flag.endswith('}')
print(flag)
