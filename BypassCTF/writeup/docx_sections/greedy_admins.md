# Greedy Admins
category: OSINT
points: 150
author: Jack Sparrow
file: Greedy Admins.zip
flag: BYPASS_CTF{make.me.richh@fam}
full: writeup/teammate/greedy_admins.txt

## Description
Everything at the last checkpoint has a price, and the traders swear the admins are the ones who keep the till.

| Price- You get |

| 05 - a hint | | 10 -an accurate hint | | 20 - the flag |

aybe they are greedy. Maybe the till has been empty all along, and all they ever wanted was for you to look up from it.

What leaves your hand does not come back. What you give is yours to choose, and if you give, sign it with the name of your people.

Have you missed anythingg???

Every trader gives a discount to the ones who look at what already sits in front of them. A screen is not only a window. Ask what it is made of.

Mind the name. A name that is spoken aloud is never the same as a name that is carried away. The username must not be ignored, yet the owner of this one would rather you forgot the part of him that was handed down from his family, and the road that starts where the name ends belongs to what you carry out as much as the name itself does. Add nothing, change nothing, take away only what he asks to be forgotten.

Note-Money is non-refundable...

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The zip holds `send_money_get_flag.jpeg`, a payment QR code. No payment is needed. The QR code decodes to a UPI payment link, and the riddle says which part of the UPI ID to keep.

### 1. Decode the QR code
The QR code is drawn as light modules on a dark background, so standard readers miss it. Convert to grayscale, crop to the code, invert, add a white border and decode with OpenCV's `QRCodeDetector`:

```
upi://pay?pa=singh.make.me.richh@fam
```

### 2. Apply the riddle to the UPI ID
- "A name that is carried away" is the value carried by the QR code, the `pa=` field.
- "The part of him that was handed down from his family" is the surname `singh`, which is removed together with the dot joining it to the rest.
- "The road that starts where the name ends" is the `@fam` handle, which stays.
- "Add nothing, change nothing" means no other edits.

That leaves `make.me.richh@fam`, which goes inside the flag format.

### Traps
- The price list and the "money is non-refundable" note are bait. Paying is never required.
- The `@fam` suffix is part of the flag.
