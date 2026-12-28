# The Breath We Lost

**Category:** Steganography · **Points:** 100 · **Author:** 4N5H-007
**Files:** `The_Breath_We_Lost.zip` (Patient_01..04.png, SHA256SUMS.txt)
**Flag:** `BYPASS_CTF{endure_and_survive}`

## Intro

Four chest radiographs and a word transmission. The note says the vocabulary is not on any single plate, that you should ignore what the eye can see, and that the smallest traces cancel one another out. That is LSB secret-sharing: the four plates' least-significant-bit planes XOR together into a hidden codebook, and the codebook decodes the transmission.

## Recover the lexicon

Each plate's LSB plane on its own is about 50% ones, pure noise, so no single plate holds anything ("not on any single plate"). XOR the LSB planes of all four plates. The result is sparse (~3.5% set) and, drawn as a black-and-white bitmap, shows a text panel: the "QUARANTINE FIELD LEXICON", a table that maps three-letter words to single characters, case sensitive.

### The XOR

`secret = (P1 & 1) ^ (P2 & 1) ^ (P3 & 1) ^ (P4 & 1)` per pixel and channel; OR the three channels and scale to 0/255 to view it.

Four random shares reveal nothing alone but XOR to the hidden plane, which is why the note says the traces "cancel one another out".

## Decode the transmission

The recovered lexicon has three groups: lowercase words (ash=a ... zip=z), an uppercase set (ape=A, bat=B, cup=C, fin=F, pin=P, sun=S, tin=T, yak=Y), and punctuation (rut=_, den={, lid=}). Translate the transmission word by word, keeping case.

### The mapping

`bat yak pin ape sun sun rut cup tin fin den elm net dew urn rag elm rut ash net dew rut sap urn rag vet ivy vet elm lid` → `BYPASS_CTF{endure_and_survive}`

## Traps

- Do not inspect a single plate. Its LSB plane is 50/50 noise; the lexicon only appears after XOR-ing all four.
- Case matters. Lowercase and uppercase are two separate word sets, and three words stand for `_ { }`.

## TL;DR

XOR the LSB planes of the four radiographs to reveal a word-to-character lexicon, then translate the transmission against it. Flag: `BYPASS_CTF{endure_and_survive}`.

## Reproduce

1. Unzip, keep the four PNGs together.
2. Run the solver (needs Pillow and numpy). It writes `lexicon.png` (the recovered vocabulary, for you to read) and prints the decoded flag.

## Full solver

```python
#!/usr/bin/env python3
"""The Breath We Lost - solver. Reads the 4 radiographs, recovers the lexicon
by XOR-ing their LSB planes, renders it to lexicon.png, then decodes the
transmission. Run from the folder holding Patient_01..04.png, or pass the dir."""
import sys, pathlib
import numpy as np
from PIL import Image

d = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
arrs = [np.array(Image.open(d / f"Patient_0{i}.png").convert("RGB")) for i in range(1, 5)]

# No single plate holds it (each LSB plane is ~50% noise); the four XOR to it.
xor = (arrs[0] & 1) ^ (arrs[1] & 1) ^ (arrs[2] & 1) ^ (arrs[3] & 1)
bitmap = (xor.any(axis=2).astype(np.uint8)) * 255
Image.fromarray(bitmap, "L").save("lexicon.png")   # the recovered vocabulary, viewable

# Lexicon read from lexicon.png (word -> one character, case sensitive).
LEX = {
    "ash": "a", "bog": "b", "cap": "c", "dew": "d", "elm": "e", "fog": "f",
    "gap": "g", "hex": "h", "ivy": "i", "jar": "j", "kit": "k", "log": "l",
    "mud": "m", "net": "n", "oak": "o", "pod": "p", "qat": "q", "rag": "r",
    "sap": "s", "tar": "t", "urn": "u", "vet": "v", "web": "w", "axe": "x",
    "yam": "y", "zip": "z", "ape": "A", "bat": "B", "cup": "C", "fin": "F",
    "pin": "P", "sun": "S", "tin": "T", "yak": "Y", "rut": "_", "den": "{",
    "lid": "}",
}
transmission = ("bat yak pin ape sun sun rut cup tin fin den elm net dew urn "
                "rag elm rut ash net dew rut sap urn rag vet ivy vet elm lid")
flag = "".join(LEX[w] for w in transmission.split())
print("FLAG:", flag)
assert flag == "BYPASS_CTF{endure_and_survive}", flag
```
