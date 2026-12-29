# What Silence Conceals
category: OSINT
points: 100
author: 4N5H-007
file: What_Silence_Conceals.zip
flag: BYPASS_CTF{Bruce_Culbreath_2024_USA}
full: writeup/What Silence Conceals.txt

## Description
Silent streets where shadows remain,
The world has forgotten every name.
Echoes linger where daylight died,
Guarded secrets sleep inside.
Hollow walls have tales to tell,
In frames where fallen memories dwell.
Deeper than what meets the eye,
Even the dead have truths to hide.

When hope collapsed and none could thrive,
Only one word was left — “SURVIVE”.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The zip holds `unknown_img.jpeg`, a 243x304 photo of a carved wooden head. The poem names the tool and the passphrase. Steghide releases a note asking for the photographer, the year and the country. The photo is a Google Maps contributor photo of an object in the Brooklyn Museum, and the credit on that photo gives the name.

### 1. Extract the hidden note
The first letters of the eight poem lines spell STEGHIDE, and the last line gives SURVIVE in capitals. Extract the JPEG from the zip without resaving it, then:

```
steghide extract -sf unknown_img.jpeg -p SURVIVE -xf hidden.txt
```

The note asks for the person who captured the image, the year and the country abbreviation, in the form `BYPASS_CTF{Name_Year_Country}`. The JPEG has no EXIF date.

### 2. Identify the object
The crown, the crystal eyes and the exposed wooden neck identify it as "Head of a Guardian", a 13th-century Kamakura-period piece in the Brooklyn Museum (accession 86.21). The museum is in New York, so the country is the USA.

### 3. Find the exact photo
Many photos of this head exist, so we matched on framing: three-quarter view, a bright white spot right of the crown, a dark upright strip behind it, a blurred red mark at left, and the sloping edge of a rectangular white plinth below the whole wooden neck. The match was in Google's photo gallery for the Brooklyn Museum listing (search "Brooklyn Museum New York photos", open the photos, choose the "Head of a Guardian" label). The thumbnail there is the same 243x304 crop, and its credit reads Bruce Culbreath.

Our script (`writeup/What Silence Conceals.txt`, also runnable with Python) compares the two images pixel by pixel. The mean absolute RGB differences are 2.45, 1.28 and 3.04 out of 255, so it is the same photo. The gallery copy has EXIF `DateTimeOriginal` 2023:12:23.

### 4. Settle the year
We submitted the name with 2023 and it was rejected. Changing only the year to 2024 was accepted. The capture date says 2023, so the checker most likely expects the upload year, which we could not see directly. The name keeps its capitalisation with an underscore for the space, and the country is `USA`.

### Traps
- Several photos of the same object from other contributors are close but not the same frame (round plinths, frontal views, a cropped neck). Two other contributor names were submitted and rejected.
- The EXIF capture year (2023) is not the accepted year.
