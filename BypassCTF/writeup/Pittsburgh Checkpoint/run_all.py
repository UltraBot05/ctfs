# python -I run_all.py <Pittsburgh_Checkpoint.cvm>   (needs numpy)
import sys,os,subprocess
D=os.path.dirname(os.path.abspath(__file__)); O=os.path.join(D,'out'); os.makedirs(O,exist_ok=True)
def run(f,*a):
    r=subprocess.run([sys.executable,'-I',os.path.join(D,f),*a],capture_output=True,text=True,encoding='utf-8')
    if r.returncode: sys.exit(f'{f} failed\n{r.stdout[-1500:]}\n{r.stderr}')
    print(f,'ok',flush=True)
run('s0.py',os.path.abspath(sys.argv[1]),O)   # CVM9 controller -> out/inner.bin
run('chain.py')                               # CVM3 program run backwards -> out/s1.bin
for i in range(1,17): run(f's{i}.py')         # answers of stage i -> out/s{i+1}.bin
flag=open(os.path.join(O,'s17.bin'),'rb').read().decode(); assert flag.startswith('BYPASS_CTF{') and flag.endswith('}')
print(flag)
