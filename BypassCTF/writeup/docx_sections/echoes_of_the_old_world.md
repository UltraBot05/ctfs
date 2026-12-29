# Echoes of the Old World
category: OSINT
points: 250
author: 4N5H-007
file: somewhere.png
flag: BYPASS_CTF{John_&_Mary}
full: writeup/echoes_of_the_old_world.md

## Description
Some places survive the end of the world. Their names rarely do.

Buried beneath the debris of an abandoned quarantine zone, a weathered photograph was recovered from a survivor's journal. On its reverse, a few words remained legible.

“I remember the evenings before the sirens, the warmth of those windows, and the quiet familiarity of that street.

We never shared a wall, though we shared a neighbour.

When they ordered us to evacuate, I left the keys beneath the counter. I thought I'd be back by morning.

Years later, someone passing through told me the old sign was gone. A different name now hangs where mine once stood.

I never learned what it was.”

The journal ends there. The street, however, still has a story to tell.

Discover the name that replaced the one left behind.

Flag Format: BYPASS_CTF{...}

## Solution
### Overview
The photo is a Warsaw street scene with an advertising column carrying a QR code and a lit "JUBILER" (jeweller) shopfront. The QR code dates the photo to the Cicada 3301 poster campaign of January 2012, which places it on ul. Oleandrów. The riddle then picks the shop two doors from the jeweller, whose current name is the answer.

### 1. Read the scene
The column carries Polish antiques adverts, the shop sign says "JUBILER" with blue diamond-lattice grilles on the upper windows, and a car plate starts with "W", which means Warsaw. There are two QR codes on the column.

### 2. Decode the small QR code
The small QR code is wrapped around the curved column. OpenCV's `detectAndDecodeCurved` reads it as a URL on `845145127.com`. That number is `503 x 509 x 3301`, the domain used by Cicada 3301 in 2012. This dates the photo to about January 2012, so 2011 Street View is the right "before" view. The large grey block on the column is a decoy.

### 3. Find the street
A reverse image search on the poster motif (QR code on an advertising column) leads to the 2012 Cicada posters, which appeared on columns in several cities including Warsaw. The documented Warsaw spot is ul. Oleandrów, around number 6.

### 4. Identify the jeweller
On Oleandrów, the jeweller is Silver-Lech (also listed as Rojewscy Biżuteria) at Oleandrów 5. The 2011 Street View capture shows the same blue lattice shutters reading "JUBILER / S", so it matches the photo. The jeweller has been there since at least 2011 and is the fixed reference point.

### 5. Apply the riddle
"We never shared a wall, though we shared a neighbour" means the narrator's shop is two units away from the jeweller. Going west along the south side of the street from the jeweller: Sen Nocy Letniej (the shared neighbour, wall to wall with the jeweller), then the last unit of no. 5 before no. 7. Google Maps lists that unit as JOHN & MARY, a leather-goods boutique at Oleandrów 5 (plus code `6289+M8`, the jeweller is `6289+M9`). Its own website gives the same address. The unit's window frame changed from blue to yellow between captures, which fits "a different name now hangs where mine once stood".

### 6. Format the flag
We kept the store's display casing and the ampersand and replaced the space with `_`. The lowercase rule from the sibling challenge did not apply here.

### Traps
- MOYA MATCHA at Oleandrów 6 was rejected. It is on the even side, across the street from the jeweller, so it cannot share a neighbour with it.
- IGEN vintage looks like the west unit on the map, but its label is offset from its pin. By longitude it sits east of JOHN & MARY.
- The Cicada numbers only date the photo. They are not part of the answer.
