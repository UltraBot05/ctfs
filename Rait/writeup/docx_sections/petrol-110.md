# Petrol 110
category: OSINT
board: GeoOSINT
points: 200
author:
file: challenge-1.zip
flag: RAITCTF{M.C_NEW_SOCIETY_HARDWARE}

## Description
I took this photo from the doorway of my uncle's shop. When I showed it to him, he asked, "Do you remember what we used to call the place?" I wish I'd turned around and taken one more photo. What name was on the old sign?

## Solution
### Overview
The handout `chal1.jpg` faces out toward a petrol station, not toward the shop sign we have to name. So we worked backward: recover the Street View panorama from the image metadata, place the building, then find the shop's former business name. The flag format has four parts, `X.X_XXX_XXXXXXX_XXXXXXXX`.

### 1. Recover the panorama
The JPEG stored a UTF-16 encoded panorama ID in its EXIF metadata. A short standard-library script reads it straight out of the archive:

```python
from zipfile import ZipFile
import re
jpeg = ZipFile('challenge-1.zip').read('Challenge-1/chal1.jpg')
needle = 'Panorama ID: '.encode('utf-16-be')
pos = jpeg.find(needle)
m = re.match(rb'(?:\x00[A-Za-z0-9_-])+', jpeg[pos + len(needle):])
print(m.group(0).decode('utf-16-be'))
```

This prints `Eqiu0cht6486B9WzDGhUJg`, which opens with `https://www.google.com/maps/@?api=1&map_action=pano&pano=Eqiu0cht6486B9WzDGhUJg`.

### 2. Place the building
The panorama sits on Manila N Road, Bantay, Ilocos Region, Philippines, captured in April 2025. Nearby landmarks include Mercury Drug and Big Curve Hardware. Panning across the road is how we matched the supplied petrol-station view to the block of shops.

![April 2025 Street View on Manila N Road, Bantay, Philippines. | This fixes the location and the row of shops the doorway photo faces.](../assets/GeoOSINT - Petrol 110/01_streetview_location.png)

![Closer Street View of the BIG CURVE HARDWARE shopfront on the same block. | Shows the modern name; the old name came from directory listings, not this sign.](../assets/GeoOSINT - Petrol 110/02_streetview_shopfront.png)

### 3. Identify the former name
Looking up the hardware shops on this block led to an older listing for M. C. New Society Hardware in Bantay, Ilocos Sur, named on Waze and on the Cybo directory. The shopfront image shows the current name, not the old sign, so the screenshots do not independently prove the rename. The name fits the four-part format, and the decisive check was the flag being accepted on the platform, as the player confirmed.
