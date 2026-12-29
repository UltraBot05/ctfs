# Petrol 110 — Geo OSINT (200 pts)

**CTF:** RAIT CTF 2026  
**Category:** Geo OSINT  
**Challenge:** Petrol 110  
**Status:** Solved — flag accepted, as confirmed by the player.  
**Flag:** `RAITCTF{M.C_NEW_SOCIETY_HARDWARE}`

## Challenge

> I took this photo from the doorway of my uncle’s shop. When I showed it to him, he asked, “Do you remember what we used to call the place?” I wish I’d turned around and taken one more photo. What name was on the old sign?

Flag format: `RAITCTF{X.X_XXX_XXXXXXX_XXXXXXXX}`

The provided ZIP contained `Challenge-1/chal1.jpg`. The photo faces out towards a petrol station, not towards the shop sign we're being asked to identify. We therefore needed to work backwards from the view to the location and then find the former shop name.

## Step 1 — Recover the original Street View panorama

A useful trick here was checking the photo's metadata, not guessing where in the world it was. The JPEG had a UTF-16 encoded `Panorama ID` in its EXIF metadata. This short Python script reproduces the extraction directly from `challenge-1.zip` (standard library only):

```python
from pathlib import Path
from zipfile import ZipFile
import re

archive = Path('challenge-1.zip')
with ZipFile(archive) as z:
    jpeg = z.read('Challenge-1/chal1.jpg')

needle = 'Panorama ID: '.encode('utf-16-be')
pos = jpeg.find(needle)
assert pos >= 0, 'Panorama ID metadata was not found'

match = re.match(rb'(?:\x00[A-Za-z0-9_-])+', jpeg[pos + len(needle):])
assert match, 'Could not parse Panorama ID'
pano_id = match.group(0).decode('utf-16-be')
print('Panorama ID:', pano_id)
print('Street View:', f'https://www.google.com/maps/@?api=1&map_action=pano&pano={pano_id}')
```

Output:

```text
Panorama ID: Eqiu0cht6486B9WzDGhUJg
Street View: https://www.google.com/maps/@?api=1&map_action=pano&pano=Eqiu0cht6486B9WzDGhUJg
```

## Step 2 — Locate the building

Opening the panorama on Google Maps places us on **Manila N Road, Bantay, Ilocos Region, Philippines**. The view from **April 2025** shows nearby landmarks including **Mercury Drug** and **Big Curve Hardware**. Panning across the street is how I matched the supplied petrol station view to the block of stores.

### Screenshot 1 — Full Street View location

![April 2025 Street View showing Mercury Drug and Big Curve Hardware across the street](screenshots/01_streetview_location.png)

This is a genuine, unaltered Street View screenshot from the investigation. It captures the street name and imagery date, and establishes the surrounding landmarks.

### Screenshot 2 — Storefront close-up

![Actual closer Street View screenshot showing Big Curve Hardware signage](screenshots/02_streetview_shopfront.png)

This is another real Street View screenshot supplied during the solve, showing the modern **BIG CURVE HARDWARE** signage. It's a closer inspection of the relevant shop row, **not** a screenshot of the former sign.

## Step 3 — Identify the former business name

Looking up the hardware businesses on this block led to an older listing for **M. C. New Society Hardware** in Bantay, Ilocos Sur. Two references to check:

- **Waze:** [M. C. New Society Hardware, Manor, Bantay](https://www.waze.com/live-map/directions/ph/ilocos-region/bantay/m.-c.-new-society-hardware?to=place.ChIJW3oTyHBljjMRf9mHIVJd5XI)
- **Cybo directory:** [Hardware stores in Bantay](https://galego.cybo.com/PH/bantay/tenda-de-ferraxes) — lists *M. C. New Society Hardware* at `H9JP+XX4, Manor, Bantay, Ilocos Sur` and *Big Curve Hardware* at `114 National Road, Bantay, Ilocos Sur`.

The two listings provide a named business associated with the location, while Street View provides the visual geographical match. The screenshots don't independently prove the historical rename. The decisive verification was submitting the candidate flag and having it **accepted by the CTF**, as confirmed by the player.

## Step 4 — Build and submit the flag

The required formatting has four components: `X.X`, `XXX`, `XXXXXXX`, `XXXXXXXX`. The name fits as follows:

| Part | Text | Length |
|---|---|---:|
| `X.X` | `M.C` | 3 |
| `XXX` | `NEW` | 3 |
| `XXXXXXX` | `SOCIETY` | 7 |
| `XXXXXXXX` | `HARDWARE` | 8 |

### Accepted flag

```text
RAITCTF{M.C_NEW_SOCIETY_HARDWARE}
```

**Verification:** The player confirmed this flag was accepted. A submission-success screenshot was not supplied, so none is included or represented as having been captured.

## Evidence bundled

- `screenshots/01_streetview_location.png` — genuine wide Street View image with location and April 2025 date.
- `screenshots/02_streetview_shopfront.png` — genuine close-up Street View image with Big Curve Hardware storefront.
- `challenge_original.jpg` — original image from the challenge ZIP, without alterations.
- `writeup.md` and `writeup.txt` — identical reproducible Markdown report.

The two screenshots are intentionally **real user-provided evidence**, not recreated web listings or AI-generated images. The online directory references above are linked as sources rather than passed off as screenshots.
