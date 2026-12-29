#!/usr/bin/env python3
"""Recover files erased in the final Git commit of the CTF archive.
Requires Python 3.9+ and git. Network access to GitHub is required.
No Python packages or GitHub login are needed for this public repository.
"""
from pathlib import Path
import subprocess
import re
import sys

URL = "https://github.com/elias-archive014/provenance.git"
BASE = Path(__file__).resolve().parent
REPO = BASE / "provenance"
DEST = BASE / "recovered_deleted"


def git(*args, as_bytes=False):
    result = subprocess.run(["git", "-C", str(REPO), *args],
                            check=True, capture_output=True)
    return result.stdout if as_bytes else result.stdout.decode("utf-8", "replace")


def main():
    if not (REPO / ".git").is_dir():
        print("[+] Cloning public Elias archive (with history)")
        subprocess.run(["git", "clone", URL, str(REPO)], check=True)
    print("[+] Commit history (oldest first):")
    print(git("log", "--reverse", "--oneline").strip())
    print("[+] Files deleted between the second and third commits:")
    deleted = git("diff", "--name-only", "--diff-filter=D", "HEAD~1", "HEAD").splitlines()
    if not deleted:
        print("[!] No deleted files found in final commit; inspect `git log --all --stat`.")
        sys.exit(2)
    for path in deleted:
        print("   ", path)
        data = git("show", "HEAD~1:" + path, as_bytes=True)
        output = DEST / path
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(data)
        print("    recovered", len(data), "bytes ->", output)
        if path.endswith((".csv", ".md", ".txt")):
            content = data.decode("utf-8", "replace")
            for hit in sorted(set(re.findall(r"VPC-[0-9]{4}-[A-Z0-9]+", content))):
                print("    INVENTORY REFERENCE:", hit)
            if "014" in content or "Voss" in content:
                for line in content.splitlines():
                    if any(t in line.lower() for t in ("014", "voss", "november")):
                        print("    SOURCE:", line[:220])
    print("[+] Next: https://voss-register-014.voss-collection.workers.dev/")
    print("[+] Enter inventory reference: VPC-1990-7F42")
    print("[+] Verify the result on the site itself; the flag is issued by that page.")


if __name__ == "__main__":
    main()
