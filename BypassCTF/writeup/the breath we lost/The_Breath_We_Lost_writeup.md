# The Breath We Lost — Writeup

**CTF:** BYPASS CTF  
**Challenge:** The Breath we lost  
**Points:** 100  
**Author:** `4N5H-007`  
**Category:** Steganography / Encoding

## TL;DR

The four X-ray images contain pieces of a hidden text image in their least significant bits (LSBs). XORing those bits *across all four images* gives a readable codebook titled **QUARANTINE FIELD LEXICON**. The codebook converts each three-letter word in the intercepted message into one character. Decoding the words gives:

`BYPASS_CTF{endure_and_survive}`

## 1. Looking at what we were given

The ZIP contains:

```text
Patient_01.png
Patient_02.png
Patient_03.png
Patient_04.png
SHA256SUMS.txt
```

The challenge also gives us this transmission:

```text
bat yak pin ape sun sun rut cup tin fin den elm net dew urn rag elm rut ash net dew rut sap urn rag vet ivy vet elm lid
```

At first, that looks like a bunch of random three-letter words. There's no obvious way to translate them until we find the missing vocabulary.

The researcher’s note has two useful hints:

> “The vocabulary is not on any single plate. Ignore what the eye can see. Even the smallest traces can cancel one another out.”

“Not on any single plate” points to **combining the four images**. “Smallest traces” points to **least significant bits**, and “cancel one another out” strongly suggests **XOR**.

## 2. Checking the images

A quick check on Linux shows all four images are 1024 × 1024 RGB PNGs:

```bash
unzip -l The_Breath_We_Lost.zip
unzip The_Breath_We_Lost.zip
file Patient_*.png
```

Their R, G and B channel values are identical at each pixel, so they are effectively grayscale images saved as RGB. We only need to inspect one channel from each PNG.

The least significant bit (LSB) is just the last bit of a byte. For instance:

- `10010010` has LSB `0`.
- `10010011` has LSB `1`.

Changing only this bit barely changes how bright a pixel looks. That's why hidden data can survive in an image without being noticeable.

## 3. XORing the LSBs

For each pixel position, we take its lowest bit from all four images and XOR the bits together:

```text
hidden_bit = (patient1 ^ patient2 ^ patient3 ^ patient4) & 1
```

XOR produces `1` when there is an odd number of set bits, and `0` otherwise. In this challenge, the individual bit planes look noisy, but the four-way XOR leaves a clean text mask.

I used Python and Pillow to make a new image: black for bit `0`, white for bit `1`.

The recovered image is called `breath_hidden_lexicon.png`. It contains the text `QUARANTINE FIELD LEXICON` and a table with the heading `TOKEN = SYMBOL | CASE SENSITIVE`.

![Recovered Quarantine Field Lexicon — the four radiographs XORed at their least significant bits](breath_hidden_lexicon.png)

> Keep the PNG in the same directory as this Markdown file so it displays correctly on GitHub or in a local Markdown preview.

The document's bottom line says:

> READ LEFT TO RIGHT. ONE TOKEN, ONE CHARACTER.  
> PRESERVE LETTER CASE AND PUNCTUATION.

This is the missing vocabulary. There is no need to bruteforce anything.

## 4. Translating the transmission

A few important entries from the recovered table are:

| Token | Character |
|---|---|
| `bat` | `B` |
| `yak` | `Y` |
| `pin` | `P` |
| `ape` | `A` |
| `sun` | `S` |
| `rut` | `_` |
| `cup` | `C` |
| `tin` | `T` |
| `fin` | `F` |
| `den` | `{` |
| `elm` | `e` |
| `net` | `n` |
| `dew` | `d` |
| `urn` | `u` |
| `rag` | `r` |
| `ash` | `a` |
| `sap` | `s` |
| `vet` | `v` |
| `ivy` | `i` |
| `lid` | `}` |

You can already see the prefix taking shape:

```text
bat yak pin ape sun sun -> BYPASS
rut cup tin fin         -> _CTF
den                     -> {
```

Continuing with every token gives:

```text
BYPASS_CTF{endure_and_survive}
```

The case-sensitive entries are important: `bat` means uppercase `B`, whereas lowercase letters have their own tokens.

## 5. Full reproducible solver

The following script **does both parts**: it reconstructs the lexicon image from the original ZIP, then decodes the intercepted message using the exact table transcribed from that revealed image. It does not need NumPy or an OCR engine.

### Requirements

Python 3 and Pillow:

```bash
python3 -m pip install Pillow
```

Save the following as `breath_solve.py` beside `The_Breath_We_Lost.zip`:

```python
#!/usr/bin/env python3
"""The Breath We Lost — reproduce the hidden lexicon and decode the flag."""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
from PIL import Image

ARCHIVE = Path(__file__).with_name("The_Breath_We_Lost.zip")
TRANSMISSION = (
    "bat yak pin ape sun sun rut cup tin fin den elm net dew urn rag "
    "elm rut ash net dew rut sap urn rag vet ivy vet elm lid"
)

# Exact transcription of the 3-column table recovered from the XOR image.
VOCAB = {
    "ash": "a", "bog": "b", "cap": "c", "dew": "d", "elm": "e",
    "fog": "f", "gap": "g", "hex": "h", "ivy": "i", "jar": "j",
    "kit": "k", "log": "l", "mud": "m", "net": "n", "oak": "o",
    "pod": "p", "qat": "q", "rag": "r", "sap": "s", "tan": "t",
    "urn": "u", "vet": "v", "web": "w", "axe": "x", "yam": "y",
    "zip": "z",
    "ape": "A", "bat": "B", "cup": "C", "fin": "F", "pin": "P",
    "sun": "S", "tin": "T", "yak": "Y",
    "rut": "_", "den": "{", "lid": "}",
}

# Open the original four PNGs directly from the ZIP. No need to unzip by hand.
with ZipFile(ARCHIVE) as archive:
    images = [
        Image.open(BytesIO(archive.read(f"Patient_{i:02}.png"))).convert("RGB")
        for i in range(1, 5)
    ]

size = images[0].size
assert all(image.size == size for image in images), "Image sizes differ"
# Each image is grayscale stored as RGB, so taking its red channel suffices.
channels = [image.getchannel("R").tobytes() for image in images]

# XOR the low bit at every pixel across ALL FOUR radiographs.
revealed = bytes(
    255 if ((a ^ b ^ c ^ d) & 1) else 0
    for a, b, c, d in zip(*channels)
)
output = Path(__file__).with_name("breath_hidden_lexicon.png")
Image.frombytes("L", size, revealed).save(output)
print(f"Recovered lexicon image: {output}")

# Transcribe the vocabulary from that image (dictionary above) and decode.
tokens = TRANSMISSION.split()
unknown = [token for token in tokens if token not in VOCAB]
if unknown:
    raise ValueError(f"Missing tokens in lexicon: {unknown}")
flag = "".join(VOCAB[token] for token in tokens)
assert flag == "BYPASS_CTF{endure_and_survive}"
print(f"Tokens decoded: {len(tokens)}")
print(f"Flag: {flag}")
```

### Run it

```bash
python3 breath_solve.py
```

Expected terminal output (the image path depends on where you saved the files):

```text
Recovered lexicon image: /path/to/breath_hidden_lexicon.png
Tokens decoded: 30
Flag: BYPASS_CTF{endure_and_survive}
```

The image embedded above (`breath_hidden_lexicon.png`) shows the original 37-entry token mapping. The script includes the **entire** mapping, not just the tokens needed for this one transmission.

## 6. What made this challenge interesting?

The trick wasn't finding something printed visibly on an X-ray. It was realizing that **four ordinary-looking images can collectively carry an invisible message**.

Looking at only one image won't recover the lexicon, and searching the transmitted words without the codebook is just guessing. Once you combine the LSBs with XOR, the remaining step is a straightforward substitution cipher.

## Flag

```text
BYPASS_CTF{endure_and_survive}
```
