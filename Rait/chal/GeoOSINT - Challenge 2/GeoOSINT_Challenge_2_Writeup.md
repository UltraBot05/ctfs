# Challenge 2 — Geo OSINT

**Category:** Geo OSINT  
**Points:** 100  
**Flag:** `RAITCTF{5_Gerbergasse}`

## 1. Inspecting the image

The challenge provided a JPEG of a narrow street and asked us to identify the street name. Instead of guessing from the buildings, I checked whether the original image still contained any useful metadata.

After extracting the ZIP, I ran the following command from the directory containing `chal2.jpg`:

```bash
exiftool chal2.jpg
```

The important part of the output was:

```text
Copyright   : Google
XP Comment  : Downloaded with Street View Download 360. Visit svd360.com for more info. Panorama ID: 9hRGotJhXiInmfc6AfsRmg
```

This revealed that the image came from Google Street View and, more importantly, that the original panorama ID was preserved in its metadata.

**Screenshot 1:** Insert the terminal screenshot showing the EXIF output, including the XP Comment and panorama ID.

## 2. Finding the street

Google Maps supports opening a Street View panorama directly using its panorama ID. I used the ID from the previous step to construct this URL:

[Google Street View panorama](https://www.google.com/maps/@?api=1&map_action=pano&pano=9hRGotJhXiInmfc6AfsRmg)

Opening the URL in a browser revealed the following location:

```text
Address: 5 Gerbergasse
City: Lucerne
Country: Switzerland
Image capture: August 2013
```

The address was displayed in the top-left corner of Google Maps. It also matched the required flag format: one character, an underscore, and eleven characters.

To reproduce the metadata extraction and URL construction in Bash:

```bash
pano=$(exiftool -s3 -XPComment chal2.jpg | sed -n 's/.*Panorama ID: //p')
printf 'Panorama ID: %s\n' "$pano"
printf 'Street View: https://www.google.com/maps/@?api=1&map_action=pano&pano=%s\n' "$pano"
```

Open the printed link and read the address displayed by Google Maps.

## 3. Flag

I replaced the space in the displayed address with an underscore and wrapped the result in the required flag format.

```text
RAITCTF{5_Gerbergasse}
```

The flag was accepted by the challenge platform.

**Screenshot 2:** Insert the screenshot of the submitted flag and the challenge's successful acceptance.

## Conclusion

The key to solving this challenge was the preserved EXIF metadata. The panorama ID eliminated the need for visual guessing and led directly to the original Street View location.
