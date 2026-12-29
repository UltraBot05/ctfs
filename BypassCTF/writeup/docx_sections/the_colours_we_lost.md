# The Colours We Lost
category: Steganography
points: 150
author: 4N5H-007
file: The_Colours_We_Lost.png
flag: BYPASS_CTF{18.607,73.875}
full: writeup/The_Colours_We_Lost_writeup.txt

## Description
Twenty years after the outbreak, a photograph was recovered from an abandoned survivor hideout.

Something about it feels wrong. The world may have lost its colours, but not everything has faded.

On the back of the photograph, someone had written:

"Three words. Three colours. One destination. Remember the order: RGB."

Recover the words and discover the location they point to.

Submit the latitude and longitude, rounded to exactly three decimal places.

Flag format: BYPASS_CTF{latitude,longitude}

## Solution
### Overview
The picture looks black and white but is stored as RGB. Each colour channel hides one word in its least significant bit. The three words, in RGB order, are a what3words address, and its coordinates rounded to three decimals are the flag.

### 1. Extract the LSB of each channel
Keep only bit 0 of each channel and draw it as black or white. StegSolve's Red, Green and Blue plane 0 views show the same.

```
img = Image.open("The_Colours_We_Lost.png").convert("RGB")
for name, ch in zip(["red", "green", "blue"], img.split()):
    ch.point(lambda v: (v & 1) * 255).save(name + "_lsb.png")
```

### 2. Read the words
Each plane shows a black box with one word in it, surrounded by noise:

| Plane | Word |
|---|---|
| Red | IRONIC |
| Green | PARTIES |
| Blue | SOGGY |

### 3. Resolve the location
"Three words, one destination" means what3words, which names every 3 m square on Earth with three words. In RGB order the address is `///ironic.parties.soggy`. We opened it on the what3words site in a browser. It lands at the Army Institute of Technology, Pune, India. The Navigate button to Google Maps puts the coordinates in the URL, `destination=18.606929,73.8751`, even when Google shows an error page.

### 4. Round
Latitude 18.606929 rounds to 18.607 and longitude 73.8751 rounds to 73.875. The flag uses the format `{latitude,longitude}` with no space.

### Traps
- The image looks greyscale, but the three channels still differ in their low bits. Check each channel's LSB separately.
- The word order matters. Use R, G, B as the note says.
