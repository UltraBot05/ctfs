# Challenge 2
category: OSINT
board: GeoOSINT
points: 100
author:
file: challenge-2.zip
flag: RAITCTF{5_Gerbergasse}

## Description
I promised a friend I'd meet them where I took this photo. When they asked for the street name, I had to send them the picture instead. What street was I standing on?

## Solution
### Overview
The handout is a cropped JPEG of a narrow street. Rather than guess the city from the buildings, we checked the file metadata. The image keeps the Google Street View panorama ID it was exported with, so we could open the exact source panorama and read the address straight off the map.

### 1. Read the image metadata
After extracting `challenge-2.zip` we ran ExifTool on `chal2.jpg`:

```bash
exiftool chal2.jpg
```

The useful part of the output was the copyright and the XP Comment field:

```text
Copyright   : Google
XP Comment  : Downloaded with Street View Download 360. ... Panorama ID: 9hRGotJhXiInmfc6AfsRmg
```

![exiftool output for chal2.jpg showing the Street View panorama ID in XP Comment. | The panorama ID points to the source Street View, so no visual guessing is needed.](../assets/GeoOSINT - Challenge 2/01.png)

### 2. Open the panorama
Google Maps can open a panorama directly by its ID. We built the URL `https://www.google.com/maps/@?api=1&map_action=pano&pano=9hRGotJhXiInmfc6AfsRmg` and opened it. The panorama placed us at 5 Gerbergasse, Lucerne, Switzerland, in imagery captured in August 2013. The address matched the format of one character, a separator, then eleven characters.

![Google Street View of the doorway at 5 Gerbergasse, Lucerne. | This is the street in the photo and gives the address the flag is built from.](../assets/GeoOSINT - Challenge 2/02.png)

### 3. Build the flag
We took the address shown by Google Maps and fit it to the required format, replacing the space with `_`. The house number and street name matched the one character then eleven character pattern exactly, which confirmed we had read the panorama correctly rather than landing on a neighbouring address. The challenge platform accepted it.

### Traps
- The street sign is not visible in the crop, so guessing from the buildings would be slow. The metadata removes the guesswork.
- The XP Comment is UTF-16 text written by Street View Download 360, so a plain string search for "Panorama ID" may miss it unless the field is decoded.
