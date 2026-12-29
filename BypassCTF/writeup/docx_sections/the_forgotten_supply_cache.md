# The forgotten supply cache
category: OSINT
points: 150
author: 4N5H-007
file: surveillance_frame_09.png
flag: BYPASS_CTF{7_eleven}
full: writeup/The_Forgotten_Supply_Cache_Writeup.txt

## Description
Before the city fell, a group of survivors marked a supply cache hidden inside a storefront.

The only surviving record is this surveillance frame. Unfortunately, the name of the reference store has been obscured.

The supplies weren't hidden there, but directly across the street.

Identify the store facing the obscured storefront.

Flag format: BYPASS_CTF{store_name}

Use lowercase letters and replace spaces with underscores.

## Solution
### Overview
The frame is a Google Street View screenshot of a corner in Lower Manhattan with one shop sign blurred. We matched it to 100 Church Street, read the hidden sign (Salad Box) in the live panorama, turned the camera around and found the shop directly opposite: 7-Eleven.

### 1. Read the frame
The image has a "(c) 2026 Google" watermark. Visible clues: NYPD vehicles, a Pret A Manger on the corner, a green subway entrance beside it, stainless-steel columns with white panels above, and a pale limestone building across the side street.

### 2. Find the corner
Those features match 100 Church Street, New York, at the corner of Church Street and Park Place. The camera stood on Park Place. The matching panorama has the same NYPD vehicles, an orange "TWO WAY TRAFFIC AHEAD" sign and a grey car in view (pano ID `OolkU_X5q2kgXpcYOxOmsQ`, heading 180).

### 3. Read the hidden sign and look across
In the live panorama the obscured sign reads SALAD BOX. Turning the same panorama to heading 30 shows the opposite side of Park Place. From left to right: The UPS Store, a black service door, then 7-Eleven.

### 4. Decide which shop faces it
Two shops are candidates, so we measured. Our write-up file is also a Python script: it checks the image hash, projects the left and right edges of each shopfront (read by eye in pixels) onto the OpenStreetMap facade lines of both buildings, and computes the overlap along Park Place.

```
b = radians(heading) + atan((x - WIDTH/2) / FOCAL)   # ray through pixel column
# intersect the ray with the facade line, project onto the street direction
overlap = max(0, min(h1, s1) - max(h0, s0))
```

The 7-Eleven frontage overlaps Salad Box. The UPS Store sits to one side with no overlap. Run it with `python -I The_Forgotten_Supply_Cache_Writeup.txt surveillance_frame_09.png`.

### 5. Format the flag
Lowercase, spaces to underscores. The accepted flag also turns the hyphen in "7-Eleven" into an underscore.

### Traps
- The UPS Store is across the street too, but offset. "Directly across" means the overlapping frontage.
