# The Fourteenth Frame
category: OSINT
board: OSINT
points: 500
author:
file: the-fourteenth-frame.zip
flag: RAIT{th3_fourt33nth_fr4m3_w4s_n3v3r_stol3n}

## Description
The handout was `the-fourteenth-frame.zip`, holding an intake PDF, an email, a press-clipping PDF, a frame image, and an Evidence folder with two photos and a page of field notes.

## Solution
### Overview
The clues identify the 1990 Isabella Stewart Gardner Museum heist, then spell out an Instagram handle. That account points to a GitHub repository whose deleted files hold an inventory reference, and a fictional register turns that reference into the flag.

### 1. Identify the museum
The email and reconstructed clipping describe two thieves in police uniforms, 13 stolen objects, a Chinese vessel, an eagle-shaped flagstaff ornament, and an 81-minute burglary. Those details fix the 18 March 1990 Gardner Museum heist in Boston. The email's point about a flag whose silk stayed while the object above it vanished is the bronze eagle finial.

![Google Maps page for the Isabella Stewart Gardner Museum, Boston. | Confirms the heist site the email and clipping point to.](../assets/OSINT - The Fourtennth Frame/0.png)

### 2. Build the handle
The field notes ask for a sculpted woman and the year she finally reached Boston. The museum catalogue calls the object "Young Woman Draped in a Peplos", delivered on 12 January 1937, giving `peplos` and `1937`. The notes then ask to match the glass Evans Way entrance in Google Maps and use the photo's month and year; the matching exterior photo is dated December 2018, written as MMYYYY, `122018`. Joined, the three parts give `peplos.1937.122018`.

### 3. Read the Instagram clues
The account `@peplos.1937.122018` is a fictional RAIT CTF account with ten posts. A sticky note on a laptop reads `elias-archive 014`, and another image is marked PRIVATE COLLECTION, LOT 014. Elias writes that the scans were kept with his code, in three commits, the last one a cleanup.

![Instagram @peplos.1937.122018 with the elias-archive 014 note and LOT 014 label. | These give the GitHub username and the auction lot to chase next.](../assets/OSINT - The Fourtennth Frame/1.png)

### 4. Recover the deleted Git files
The note turns into the GitHub user `elias-archive014`, repository `provenance`. It has three commits, the last removing files, so we inspect the commit before it:

```bash
git clone https://github.com/elias-archive014/provenance.git
git -C provenance log --reverse --oneline
git -C provenance show HEAD~1:research/catalogue.csv
```

The recovered catalogue gives the full inventory reference `VPC-1990-7F42` (lot 014, Voss Private Collection, Adrian Voss, 17 November 1994). No supplied screenshot covers this Git recovery; it is reproduced from the commands above.

### 5. Query the register
The repository links a fictional register. Under Inventory search we enter `VPC-1990-7F42` and click Retrieve record. The record returns LOT 014 / 17 NOVEMBER 1994, signed by Adrian Voss, and describes a photograph of the reverse of the frame for Vermeer's The Concert, with Elias's note that the fourteenth was a frame of film filed as a painting. The page displays the flag.

![The Voss register after searching VPC-1990-7F42, showing the record and flag. | The register page is where the final flag is issued.](../assets/OSINT - The Fourtennth Frame/2_flag.png)

### Traps
- The site issues the flag as `RAIT{...}`, not `RAITCTF{...}`.
- The theft took 13 objects; the fourteenth frame is photographic film, not a painting.
- The lot number alone will not match; the register needs the full inventory reference.
- The flag is read off the register page; our notes do not record platform acceptance.
