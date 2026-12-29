"""Boston Ash Archive, end to end. Needs z3-solver (and whatever run.py imports).
Usage: python solve.py Boston_Ash_Archive.sqlite   (writes its working files to ./work)

layer1.py rebuilds the RAID stripes (v1 -> v2), layer2.py replays the journal (v2 -> v3).
v3 holds the 32 token puzzles. We solved those separately, so TOKEN is the recorded result;
the SHA-256 check below fails if it is wrong. run.py then solves the 20 batches."""
import hashlib, hmac, json, shutil, sqlite3, subprocess, sys, zlib
from pathlib import Path

TOKEN = "45d7a76f213668f23547840b8f8f473bd12a51839ba4e7f2dcfa395645d51eb0"
here, work = Path(__file__).resolve().parent, Path("work")
work.mkdir(exist_ok=True)
shutil.copy(sys.argv[1], work / "v1.sqlite")

def run(name):
    print("==", name, flush=True)
    subprocess.run([sys.executable, "-X", "utf8", "-u", str(here / name)], cwd=work, check=True)

run("layer1.py")
run("layer2.py")

rules, data = sqlite3.connect(work / "v1.sqlite").execute("select description, data from sealed_evidence").fetchone()
rules = json.loads(rules)
key, nonce = hashlib.sha256(TOKEN.encode()).digest(), bytes.fromhex(rules["nonce"])
stream = b"".join(hmac.new(key, nonce + i.to_bytes(4, "big"), "sha256").digest() for i in range(len(data) // 32 + 1))
evidence = zlib.decompress(bytes(a ^ b for a, b in zip(data, stream)))
assert hashlib.sha256(evidence).hexdigest() == rules["sha256"], "wrong token"
(work / "evidence.sqlite").write_bytes(evidence)
print("evidence opened", len(evidence), "bytes, sha256 ok")

run("run.py")
