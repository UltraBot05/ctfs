"""WLF Midnight Dispatch: rebuilds the inner capture, solves records 1 to 17 and prints the flag. Needs numpy.
Usage: python solve.py WLF_Midnight_Dispatch.pcap   (writes its working files to ./work)
s1 = IPv4 reassembly, run1/run2 = outer streams, run3/s4 = inner capture and dispatch,
n = open the next record, pN = the two puzzles of record N, r = shared helpers."""
import shutil, subprocess, sys
from pathlib import Path

here, pcap = Path(__file__).resolve().parent, str(Path(sys.argv[1]).resolve())
shutil.rmtree("work", ignore_errors=True)
work = Path("work"); work.mkdir()
for f in here.glob("*.py"):
    if f.name != "solve.py":
        shutil.copy(f, work)

def run(name, *args):
    print("==", name, flush=True)
    r = subprocess.run([sys.executable, "-X", "utf8", name, *args], cwd=work, capture_output=True, text=True, encoding="utf8")
    if r.returncode:
        sys.exit(r.stdout[-2000:] + r.stderr)
    return r.stdout

run("run1.py", pcap, "s1.py")
for name in ("run2.py", "run3.py", "s4.py"):
    run(name)
for n in range(1, 18):
    run("n.py")
    run(f"p{n}.py")
print(run("n.py").strip()[-300:])
