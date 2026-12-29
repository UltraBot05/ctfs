# Free Bonusssss
category: Miscellaneous
points: 100
author: Jack Sparrow
file: none
flag: BYPASS_CTF{F0LL0W_GuYS}
full: writeup/Free_Bonusssss_Writeup.txt

## Description
FOLLOW FOR FLAG !

Don't just follow us. Explore us too !

## Solution
### Overview
There is no handout. The flag was shown in the last segment of the organisers' Instagram story, typed into this challenge's own submission box inside a screen recording of the CTF platform.

### 1. Find the account
The CTFtime event page says the CTF is run by the ISDF club at AIT Pune. The club's Instagram account links to the event account `@bypass_ctf`, whose bio has a Linktree with the other channels (Discord, LinkedIn, Unstop, WhatsApp).

### 2. Watch the live story to the end
Stories only load when logged in, so we logged in and followed `@bypass_ctf`. Its profile picture had a coloured ring, which marks an active story. The last segment was a 56-second screen recording of the platform with the caption "Haveee a lookk on our Platform" and a "Don't Skipppp" warning. In the final few seconds the recording opens the Free Bonusssss popup and types the flag into the box. Stories expire after 24 hours, so this step only worked during the event.

### 3. Fix the flag as typed
The recording shows `BYPASS_CTF[FOLLOW_GuYS]`. Three fixes were needed: square brackets become braces as on every other flag, the O's in FOLLOW are zeros, and the mixed casing `GuYS` is kept exactly.

### Traps
- The submission box was pre-filled with a joke line. It is only the normal flag box.
- Two WhatsApp voice notes circulating during the event looked like stego carriers. They had no appended data, normal speech spectrograms and lossy MP3 encoding, so they were unrelated.
- The permanent posts and highlights do not show the flag. Only the live story did.
