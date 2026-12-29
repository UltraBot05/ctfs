# The Fourteenth Frame — RAIT CTF 2026 (500 points, OSINT)

**Challenge:** *The Fourtennth Frame* (challenge listing; *The Fourteenth Frame* in the supplied intake PDF)  
**Category:** OSINT  
**Final flag, displayed by the fictional inventory website:** `RAIT{th3_fourt33nth_fr4m3_w4s_n3v3r_stol3n}`  
**Verification status:** Flag visibly revealed by the challenge website in Screenshot 3. The competition's **accepted submission screen was not provided**, so this writeup does not claim platform acceptance.

## Files and setup

The original `the-fourteenth-frame.zip` provides seven artifacts:

```text
01-Intake.pdf
02-Last-Mail.eml
03-Clipping.pdf
04-Frame.png
Evidence/IMG_0418.webp
Evidence/IMG_0419.webp
Evidence/Field-Notes.png
```

Read the email, PDF clues, and field notes first. No account login, scraping, messaging, or onsite activity is required for the public research stages. The final website itself is the challenge-provided fictional archive.

## 1. The email points to a real art theft

The `02-Last-Mail.eml` from Elias mentions empty frames and a flag whose silk remained in place, while an object above it disappeared. The reconstructed press clipping describes two thieves in police uniforms, 13 losses, a Chinese vessel, an eagle-shaped flagstaff ornament, and an 81-minute burglary.

Those details identify the **18 March 1990 Isabella Stewart Gardner Museum heist in Boston**. The FBI lists the missing **bronze eagle finial**, mounted on a Napoleonic flagpole, which could look gold despite being bronze. This is the distinction the email asks us to notice. The stolen 13 objects included Vermeer's *The Concert*.

Evidence:
- Official museum theft summary: https://www.gardnermuseum.org/es/node/4505
- FBI eagle finial: https://www.fbi.gov/image-repository/napolean-eagle/view
- FBI case history: https://www.fbi.gov/history/cases-and-criminals/isabella-stewart-gardner-museum-heist

This identifies the place; the flag is **not** in the publicly documented theft facts.

## 2. The statue provides `peplos` and `1937`

The supplied `Evidence/IMG_0419.webp` shows the museum courtyard/arches. The accompanying notebook points to a sculpted woman and the year she **finally arrived in Boston**, not the date it was made.

The Gardner Museum's own catalogue calls the object **Young Woman Draped in a Peplos**. The museum records the sculpture's delivery on **12 January 1937** after an extended stay in Rome. Thus the first two components of the notebook's handle are:

```text
peplos.1937
```

Official catalogue: https://www.gardnermuseum.org/experience/collection/11260

## 3. The modern entrance provides `122018`

`Evidence/IMG_0418.webp` shows the museum's modern **glass-fronted Evans Way visitor entrance**. The notebook instructs us to match this scene in Google Maps and use the image's **month and year**.

A matching exterior 360-degree photo on Google Maps is labeled **Dec 2018**. We therefore write the date as **MMYYYY = 122018**, not `201812` or `2018`. The photo is a user-contributed Google Maps panorama, not proof that Google itself took the photo.

![Screenshot 1 — Matching exterior photo dated December 2018](screenshots/01_google_maps_dec_2018.webp)

**Screenshot 1:** A real screenshot supplied during the solve, showing the glass museum entrance and the Google Maps `Dec 2018` label. Earlier indoor June 2021 and snowy March 2017 photos were not the matching scene.

## 4. Instagram reveals the archive name and the number 014

Joining the three notebook components gives the account:

```text
@peplos.1937.122018
https://www.instagram.com/peplos.1937.122018/
```

This account exists, explicitly identifies itself as a fictional RAIT CTF account, and contains ten posts. Important details visible in the supplied screenshots and captions:

- A yellow sticky note on a laptop reads **`elias-archive.014`**.
- Another picture is marked **`PRIVATE COLLECTION — LOT 014`**.
- Elias's last post says the scans were kept **with his code**, mentions **three commits**, and describes the **last commit as a cleanup**.
- Another caption says one scan shows the frame while the other shows where to find the signature; one was removed from the public folder.

![Screenshot 2 — Instagram profile and the sticky note / Lot 014](screenshots/02_instagram_archive_clues.webp)

**Screenshot 2:** Original user-supplied Instagram screenshot (not a generated mockup). Both the yellow note and Lot 014 label are visible.

The phrase "with my code" plus "three commits" directs us to Git history, rather than trying to guess a flag from the Instagram pictures.

## 5. Recover the deleted Git files

The GitHub account name turns the note's `elias-archive.014` into `elias-archive014`, leading to:

```text
https://github.com/elias-archive014/provenance
```

Its repository description says it contains a personal research archive about art provenance. It has **three commits**; the last one is a cleanup that removed files.

Reproduce the discovery using git (Windows PowerShell, macOS Terminal, or WSL):

```bash
git clone https://github.com/elias-archive014/provenance.git
cd provenance
git log --reverse --oneline
git diff --name-status HEAD~1 HEAD
git show HEAD~1:research/catalogue.csv
```

`HEAD~1` is the commit immediately before cleanup. A reader can inspect other removed files by running:

```bash
git diff --name-only --diff-filter=D HEAD~1 HEAD
# For each path printed:
git show HEAD~1:path/to/deleted-file
```

The deleted catalogue and research notes establish these case details:

| Field | Value |
|---|---|
| Auction lot | `014` |
| Inventory reference | **`VPC-1990-7F42`** |
| Private collection | Voss Private Collection |
| Collector | Adrian Voss |
| Acquisition date | 17 November 1994 |
| Status | Disputed / omitted from public register |

The Git data provides the **full inventory reference**. The lot number by itself is insufficient for the register search.

### Full self-contained Git recovery script

Save this as `recover_git.py` in an empty working directory and run `python recover_git.py`. It requires only Python and git and restores all files deleted by the last commit. The same script is included separately beside this writeup.

```python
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
```

**Reproduction check:** `git log` should display three commits, and the recovered `research/catalogue.csv` should include `VPC-1990-7F42`. These are documented source values, not a fabricated terminal-execution transcript; the live Git clone cannot be performed in this writeup's offline build environment.

## 6. Submit the inventory reference to the Voss register

The repository's About section links to its dedicated fictional register:

https://voss-register-014.voss-collection.workers.dev/

Under **Inventory search**, enter exactly:

```text
VPC-1990-7F42
```

Click **Retrieve record**. The response displayed on the page contains:

- `LOT 014 / 17 NOVEMBER 1994`
- Signed for by **Adrian Voss**.
- The folder held **a photograph of the reverse of the frame associated with *The Concert* by Johannes Vermeer**; the painting itself was never delivered as part of that fictional transaction.
- Elias's explanation: **the fourteenth was a frame of film**; its photograph had been classified as a painting.
- The final `RAIT{...}` string.

![Screenshot 3 — Inventory search reveals the answer and flag](screenshots/03_voss_register_flag.webp)

**Screenshot 3:** Real screenshot from the challenge register, supplied after entering the verified inventory reference. The complete flag is visible. This screenshot is **not** a competition flag-acceptance screen.

## Final flag

```text
RAIT{th3_fourt33nth_fr4m3_w4s_n3v3r_stol3n}
```

The twist in the title is deliberate: the historical theft involved **13 stolen objects**. The fictional "fourteenth frame" was **photographic film**, specifically a photograph of the reverse of a painting frame, mistakenly recorded as though it were another painting. The repository history and private inventory connect the fictional archive to this explanation.

## Evidence and limits

The three screenshots included in this package are the genuine user-provided Google Maps, Instagram, and inventory-site captures. They were neither generated nor edited to invent acceptance. The final flag was **read directly from the displayed inventory record**, while the user has not yet reported whether the RAIT CTF submission field accepted it.

In terms of sources, the Gardner theft and statue data are real-world historical facts, while **Elias, Adrian Voss, the private collection and the archive are fictional CTF materials** (as the original `01-Intake.pdf` expressly states).

**Evidence files:**

```text
screenshots/01_google_maps_dec_2018.webp
screenshots/02_instagram_archive_clues.webp
screenshots/03_voss_register_flag.webp
```
