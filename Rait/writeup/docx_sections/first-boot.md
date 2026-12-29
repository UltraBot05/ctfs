# First Boot
category: Reverse Engineering
board: Rev
points:
author:
file: first-boot.zip
flag: RAITCTF{6706713b5ae121a7}

## Description
We were handed first-boot.zip, which unpacks to a boot-sector artifact and a manifest. The task is to pick the right sector, read its boot check, and reverse it to recover the access code that becomes the flag.

## Solution
### Overview
The handout hides a 512-byte boot sector whose check compares each input byte against a stored table after a position-dependent XOR. We match the README label against the manifest to pick the right build, pull the sector, read the table, and invert the check to get the 16-character access code.

### 1. Identify the sector
The README carries the label `83c7c1d2a8`. Matching it against the manifest selects build B14fb at LBA 0x14fb. The chosen sector is 512 bytes and ends with the BIOS signature `55 aa`.

![The README label matched in shipping.csv to a build and LBA, with the 55 aa sector. | Fixes which 512-byte sector holds the boot check we need to reverse.](../assets/Rev - First Boot/First_Boot_01_artifact.png)

### 2. Read the stored table
The boot check compares against a 16-byte table at sector offset 0x1ee.

```
f0fae4edd5d8c395cb64692228104918
```

### 3. Invert the check
Each character is accepted when it matches the table after an XOR whose key starts at 0xc6 and steps by 7.

### Boot check
```
input[i] XOR ((0xc6 + 7*i) mod 256) == table[i]
```

Rearranging for `input[i]` recovers the 16-character access code, which forms the flag body.

![Reversing the per-byte check against the table to recover the access code. | The recovered code decodes cleanly and gives the flag.](../assets/Rev - First Boot/First_Boot_02_decode_flag.png)
