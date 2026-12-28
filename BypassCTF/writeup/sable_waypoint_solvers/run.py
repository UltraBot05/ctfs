# Runs the whole chain: dispatch -> records 1..54 -> flag. Needs numpy, scipy, z3-solver, pillow and node.
import os, subprocess, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from drv import go
assert go(0, ['DISPATCH-5F3100691AD21B69D9C9035F8BB05A2953848C23088A9C43'], 100)
for n in range(1, 55):
    r = subprocess.run([sys.executable, f's{n}.py'], capture_output=True, text=True, encoding='utf8')
    if f'OPENED {n+1} ' not in r.stdout:
        sys.exit(f'record {n} failed\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}')
    print('record', n, 'ok', flush=True)
print(open('r55.html', encoding='utf8').read())
