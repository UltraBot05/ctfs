"""Mercy's Last Resonance: runs stages s1 to s5 and prints the flag. Needs numpy.
Usage: python solve.py Mercys_Last_Resonance.wav   (writes its working files to ./work)"""
import shutil, subprocess, sys
from pathlib import Path

here, wav = Path(__file__).resolve().parent, str(Path(sys.argv[1]).resolve())
work = Path("work"); work.mkdir(exist_ok=True)
for name in ("s1", "s2", "s3", "s4", "s5"):
    shutil.copy(here / f"{name}.py", work)
    print("==", name, flush=True)
    subprocess.run([sys.executable, "-X", "utf8", f"{name}.py", wav], cwd=work, check=True)
