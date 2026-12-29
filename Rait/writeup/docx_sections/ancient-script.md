# Ancient Script
category: Reverse Engineering
board: Rev
points: 100
author:
file: ancient-script.zip
flag: RAITCTF{9146c7d57233f092}

## Description
We were handed ancient-script.zip, which unpacks to a short README and a 4096-line scrolls.txt where every line holds an independent Brainfuck program after a tab. The README asks us to recover the 16-character key that makes the folio-2794 program print YES.

## Solution
### Overview
The handout is a pile of Brainfuck programs, one per line, keyed by a folio id. The README points at folio 2794 and tells us the cells are zero-initialized and wrap at 8 bits. That program is 16 identical blocks followed by a small printer. Each block only accepts one input byte, so the key falls straight out of counting the plus and minus signs in each block.

### 1. Find folio 2794
We unzip the archive, read the README, and pull the right line out of scrolls.txt. Each line is a folio id, a tab, then the program, so a grep for the id isolates folio 2794.

```bash
grep '^folio-2794' scrolls.txt | cut -c1-300
```

![Unzip, README, and the grep that isolates the folio-2794 line in scrolls.txt. | Confirms which of the 4096 programs we have to solve and that the README drives it.](../assets/Rev - Ancient Script/pdf_01.png)

### 2. Read the block structure
The program is 16 repeats of the same shape, then a printer. Each block is a comma that reads one character, a run of plus and minus that adds a constant, and `[[-]>[-]+<]` that acts as a "did it not reach zero" flag. After all 16 checks the printer prints YES only if that flag never got set.

### 3. Recover each key byte
Splitting the line on `[[-]>[-]+<]` gives 17 pieces: the first 16 are the checks, the last is the printer. A block accepts the byte `c` where `(c + delta) mod 256 = 0`, so:

### Per-block key byte
```
delta = (count of '+') - (count of '-')
c     = (-delta) mod 256
```

Each block is satisfied by exactly one byte, which is why no guessing is needed. Reading the recovered bytes top to bottom gives the 16-character key, which the README says to submit in lowercase.

### 4. Confirm with an interpreter
To avoid trusting the arithmetic blindly, we wrote a tiny Brainfuck interpreter in Python. The same script splits the line, counts the signs, and runs folio 2794 on the recovered key.

![The solver counts the plus and minus runs and runs the program on the recovered key. | The correct key prints YES and a wrong key prints NO, confirming the result.](../assets/Rev - Ancient Script/pdf_02.png)
