"""FEDRA Blackout Logs: repairs the image, opens all 17 blocks and prints the flag.
Usage: python solve.py FEDRA_Blackout_Logs.img   (writes its working files to ./work)
s1 = drive repair, s2 = history walk, s3 = block decryption, qN = puzzle N (some solve N and N+1)."""
import shutil, subprocess, sys
from pathlib import Path

here, img = Path(__file__).resolve().parent, str(Path(sys.argv[1]).resolve())
work = Path("work"); work.mkdir(exist_ok=True)
for f in here.glob("*.py"):
    if f.name != "solve.py":
        shutil.copy(f, work)

def run(name, *args):
    print("==", name, *args, flush=True)
    subprocess.run([sys.executable, "-X", "utf8", name, *args], cwd=work, check=True, stdout=subprocess.DEVNULL)

run("s1.py", img)
run("s2.py")
for block in range(1, 17):
    run("open_block.py", str(block))
    for q in (2 * block - 1, 2 * block):
        if (work / f"q{q}.py").exists():
            run(f"q{q}.py")
        assert (work / f"a{q}.json").exists(), f"no answer for puzzle {q}"
run("open_block.py", "17")
print((work / "p17" / "raw").read_text().strip())
