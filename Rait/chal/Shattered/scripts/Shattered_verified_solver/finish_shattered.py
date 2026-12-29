"""Finish Shattered's VDF once all 8,589,934,592 squarings complete.

Needs: Python 3, g++ and libgmp-dev installed; ledger.txt next to script.
Usage: python3 finish_shattered.py
Progress is checkpointed and resumed automatically.
"""
import hashlib
import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent
ledger = json.loads((ROOT / 'ledger.txt').read_text())
exe = ROOT / 'shattered_timelock'
source = ROOT / 'shattered_timelock.cpp'
if not exe.exists() or exe.stat().st_mtime < source.stat().st_mtime:
    subprocess.run(['g++', '-O3', '-std=c++17', str(source), '-lgmp', '-o', str(exe)], check=True)

result = subprocess.run([
    str(exe), format(ledger['N'], 'x'), format(ledger['g'], 'x'),
    str(ROOT / 'shattered_vdf.checkpoint')
], check=True, stdout=subprocess.PIPE, text=True)
y = int(result.stdout.strip(), 16)
assert 0 <= y < ledger['N']
mask = hashlib.shake_256(y.to_bytes(256, 'big')).digest(len(bytes.fromhex(ledger['tail'])))
tail = bytes(a ^ b for a, b in zip(bytes.fromhex(ledger['tail']), mask))
prefix = 'RAITCTF{shattr-7XnxMJcmzi5CgoxJta8IWZE4ulIMg7Ovt'
flag = prefix + tail.decode('ascii')
assert flag.startswith('RAITCTF{') and flag.endswith('}'), repr(flag)
print(flag)
