# Quarantine Zone Perimeter
category: OSINT
points: 100
author: Jack Sparrow
file: wowww.png
flag: BYPASS_CTF{JV4G+Q2}
full: writeup/Quarantine_Zone_Perimeter_Writeup.txt

## Description
The picture was taken from outside the wall. Nothing on it says whose wall it is, and the sign that would have told you was cut out of the frame. But the survivors never marked their camps; they marked what stood beside them. Look past the wall, and find the one place nearby that everyone in this city could name.

Flag format: BYPASS_CTF{CODE}

## Solution
### Overview
The image is a Google Street View capture of a road beside a pink compound wall with the entrance sign cropped out. The wall is the Army Institute of Technology (AIT) in Pune, which organises the CTF. The "CODE" is the Google Maps plus code of that place.

### 1. Read the image
`wowww.png` has a Google Street View watermark, a pink wall with a red border and part of a cream-and-red building on the left. There is no name to search for.

### 2. Guess and confirm the location
The CTFtime event page lists AIT Pune as the organiser. Image results for "Army Institute of Technology Pune entrance" show a very similar wall and colour scheme. To confirm, open AIT on Google Maps, drop into Street View on the public road outside, and turn towards the entrance. The pink wall with red trim, the cream entrance wall with horizontal lines and the large leaning tree all match. The wider view also shows the "ARMY INSTITUTE OF TECHNOLOGY" sign that was cropped out of the challenge image.

### 3. Take the plus code
Leave Street View and open the college's information panel. Google Maps shows the plus code `JV4G+Q2 Pune, Maharashtra`. The flag uses only the short code, with the `+`, and without the city name or PIN code.
