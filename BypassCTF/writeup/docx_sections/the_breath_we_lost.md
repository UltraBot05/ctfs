# The Breath We Lost
category: Steganography
points: 100
author: 4N5H-007
file: The_Breath_We_Lost.zip
flag: BYPASS_CTF{endure_and_survive}
full: writeup/The_Breath_We_Lost.md

## Description
The quarantine ward was abandoned before its final patients could be evacuated. Four radiographs remained in the archive, alongside an unfamiliar transmission.

The last researcher left behind a note:

"The vocabulary is not on any single plate. Ignore what the eye can see. Even the smallest traces can cancel one another out."

The surviving transmission reads:

bat yak pin ape sun sun rut cup tin fin den elm net dew urn rag elm rut ash net dew rut sap urn rag vet ivy vet elm lid

Recover the missing vocabulary and decipher the transmission.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The zip holds four chest X-ray PNGs (`Patient_01.png` to `Patient_04.png`) and `SHA256SUMS.txt`. The note points at least significant bits ("smallest traces") and at XOR ("cancel one another out"). Each plate's LSB plane is a random share. XORing all four gives a hidden word list that decodes the transmission. Our solver is in `writeup/The_Breath_We_Lost.md` (Pillow, numpy).

### 1. XOR the LSB planes
Each LSB plane on its own is about 50% ones, which is noise. The XOR of all four is about 3.5% ones. Drawn as black and white, with the three channels ORed together, it shows a text panel titled "QUARANTINE FIELD LEXICON" that maps three-letter words to single characters.

```
xor = (a[0] & 1) ^ (a[1] & 1) ^ (a[2] & 1) ^ (a[3] & 1)
bitmap = xor.any(axis=2).astype(np.uint8) * 255
```

### 2. Read the lexicon
The lexicon has three groups and is case sensitive:

- lowercase words for a to z (for example `ash`=a, `dew`=d, `elm`=e, `net`=n, `rag`=r, `sap`=s, `urn`=u, `vet`=v, `ivy`=i)
- a second set for capitals: `ape`=A, `bat`=B, `cup`=C, `fin`=F, `pin`=P, `sun`=S, `tin`=T, `yak`=Y
- punctuation: `rut`=_, `den`={, `lid`=}

### 3. Decode the transmission
Translate the transmission word by word, keeping case. `bat yak pin ape sun sun rut cup tin fin den` gives the `BYPASS_CTF{` prefix, and the remaining words spell the flag body and the closing brace.

### Traps
- A single plate shows nothing. The lexicon only appears after XORing all four planes.
- Case matters. Lowercase and capital letters use two separate word sets, and three words stand for `_ { }`.
