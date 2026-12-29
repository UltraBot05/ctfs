# Grocery Shopping — Geo OSINT

**Points:** 100  
**Flag:** `RAITCTF{СУПЕРМАРКЕТ_24}`

## 1. Checking the image metadata

The challenge showed a photograph of a street corner and asked what the sign above the grocery shop window across the street said. The supplied image was named `chal3.jpg`.

After extracting the archive, I checked the JPEG metadata using ExifTool:

```bash
exiftool chal3.jpg
```

The relevant output was:

```text
Copyright  : Google
XP Comment : Downloaded with Street View Download 360. Visit svd360.com for more info. Panorama ID: aOiZSzOqe9yp0LU_V7gZbw
```

The XP Comment field revealed the original Google Street View panorama ID. This meant I could recover the full surroundings of the cropped image rather than trying to identify the city from visual clues alone.

**Screenshot 1:** Insert the ExifTool output showing the panorama ID.

## 2. Recovering the full Street View panorama

I constructed a Google Maps URL using the extracted panorama ID. The following Bash commands reproduce the extraction and URL generation:

```bash
pano=$(exiftool -s3 -XPComment chal3.jpg | sed -n 's/.*Panorama ID: //p')
printf 'Panorama ID: %s\n' "$pano"
printf 'Street View: https://www.google.com/maps/@?api=1&map_action=pano&pano=%s\n' "$pano"
```

Opening the [Street View panorama](https://www.google.com/maps/@?api=1&map_action=pano&pano=aOiZSzOqe9yp0LU_V7gZbw) revealed 6 2-Oy Shchemilovskiy Pereulok, Moscow, Russia, in imagery captured in May 2019.

I matched the pharmacy, green cross, pedestrian crossing and traffic light against the original image. Since the challenge said the photographer crossed the street to buy dinner, I rotated the panorama toward the opposite corner.

The shop window had a large sign reading:

```text
СУПЕРМАРКЕТ 24
```

**Screenshot 2:** Insert the Street View screenshot showing the supermarket sign (the third view of the four captured angles).

## 3. Formatting the flag

The sign translates to "SUPERMARKET 24", but the challenge asks what the sign actually said. The Latin-letter version was rejected, so I preserved the original uppercase Cyrillic letters and replaced the space with an underscore.

The final accepted flag was:

```text
RAITCTF{СУПЕРМАРКЕТ_24}
```

To print the exact confirmed flag in a UTF-8 terminal:

```bash
printf '%s\n' 'RAITCTF{СУПЕРМАРКЕТ_24}'
```

**Screenshot 3:** Insert the successful flag submission.

## Conclusion

The main breakthrough was finding the panorama ID in the JPEG metadata, which allowed the entire intersection to be inspected. The final detail was preserving the original Cyrillic spelling rather than translating the shop sign into English.
