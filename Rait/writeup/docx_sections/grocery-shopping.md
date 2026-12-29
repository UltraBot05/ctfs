# Grocery Shopping
category: OSINT
board: GeoOSINT
points: 100
author:
file: challenge-3.zip
flag: RAITCTF{СУПЕРМАРКЕТ_24}

## Description
I took this photo while waiting for the light to change. A minute later, I crossed the street to pick up something for dinner. What did the sign above the shop window say?

## Solution
### Overview
The handout is a cropped photo of a street corner. The same trick as the other Geo OSINT images applies: the JPEG still carries the Google Street View panorama ID in its metadata, so we recovered the whole intersection instead of identifying the city from visual clues.

### 1. Read the image metadata
After extracting the archive we ran ExifTool on `chal3.jpg`:

```bash
exiftool chal3.jpg
```

The XP Comment field held the panorama ID:

```text
Copyright  : Google
XP Comment : Downloaded with Street View Download 360. ... Panorama ID: aOiZSzOqe9yp0LU_V7gZbw
```

![exiftool output for chal3.jpg showing the Street View panorama ID. | The ID lets us reopen the whole intersection, not just the cropped view.](../assets/GeoOSINT - Grocery Shopping/01.png)

### 2. Find the shop
We opened `https://www.google.com/maps/@?api=1&map_action=pano&pano=aOiZSzOqe9yp0LU_V7gZbw`, which placed us on 2-Oy Shchemilovskiy Pereulok, Moscow, Russia, in May 2019 imagery. We matched the pharmacy, green cross, pedestrian crossing and traffic light against the original crop. Since the photographer crossed the street to buy dinner, we rotated the panorama toward the opposite corner, where the shop window carried a large sign reading СУПЕРМАРКЕТ 24.

![Google Street View of the СУПЕРМАРКЕТ 24 shopfront across the Moscow junction. | This is the sign the challenge asks for, shown in its original Cyrillic.](../assets/GeoOSINT - Grocery Shopping/02.png)

### 3. Format the flag
The sign reads "Supermarket 24" in English, but the Latin spelling was rejected. The challenge asks what the sign actually said, so we kept the original uppercase Cyrillic letters and replaced the space with `_`. That version was accepted.

### Traps
- The answer is the exact text on the sign, not a translation, so an English transliteration fails.
- The grocery shop is on the far corner, not the pharmacy with the green cross in the original crop. We had to rotate the panorama across the crossing to read it.
