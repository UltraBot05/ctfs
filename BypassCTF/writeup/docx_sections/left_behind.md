# Left Behind
category: OSINT
points: 250
author: Jack Sparrow
file: you_cant_find.png
flag: BYPASS_CTF{Dighe_08012024}
full: writeup/Left_Behind_writeup.txt

## Description
You are standing on the wrong road. The name on that board is a doorway, not a destination, and the door is shut. But doors open for those who know which last letter to change.

Where the new name leads, travellers once knew the place by another name, short and rustic, spoken by grandfathers who never saw the new sign. Someone with a stamp and a signature decided it should no longer be called that and changed

Flag format: BYPASS_CTF{oldname_DDMMYYYY}

Don't forget the state where the organising club is based.

## Solution
### Overview
The image (a green ridge with a city around it) carries no usable metadata. The riddle does the work. The organising club is at AIT Pune, on Dighi Hills. Changing the last letter of "Dighi" gives "Dighe", a Maharashtra railway station that was officially renamed Digha Gaon. The flag is the old name plus the date of the state's renaming letter.

### 1. Check the image
`exiftool -a -G1 -s you_cant_find.png` and `strings` showed no GPS, no camera data and nothing appended after the image end. A basic bit-plane look showed no hidden text and no readable signboard. We moved on to the text.

### 2. Find the organiser's state
Bypass CTF is run by the ISDF club at the Army Institute of Technology (AIT), Pune. An Unstop listing for an earlier edition names AIT Pune. The state is Maharashtra.

### 3. Find the board
AIT's postal address is Alandi Road, Dighi Hills, Pune. We took "Dighi" as the name on the board. This is our reading of "the wrong road": we never saw a physical board in the image.

### 4. Change the last letter
Dighi becomes Dighe. Dighe was the first name given to a suburban railway station between Airoli and Thane, also in Maharashtra. The station was renamed Digha Gaon, so the old, "short and rustic" name is Dighe.

### 5. Find the renaming date
Central Railway's Advance Rates Notification No. 2 of 2024 records the change and cites the Maharashtra government's renaming letter dated 08/01/2024. The PDF is a scan and its machine text is garbled, so we read the date by eye. In DDMMYYYY form that is `08012024`.

### Traps
- The image is a dead end. No EXIF, no appended data, no visible sign.
- Two dates appear in the railway notice. The flag uses the state government's letter (08/01/2024), not the date of the railway's own notice.
