# Dead Weight
category: OSINT
board: OSINT
points: 100
author:
file: dead-weight.zip
flag: RAITCTF{50327577_53520758_46415178_48134268_46116019}

## Description
The handout was `dead-weight.zip`, containing a PDF briefing (`Dead-Weight.pdf`) and a CSV of masked reel and gravimeter values (`Splice.csv`).

## Solution
### Overview
The PDF describes Apollo 17's Traverse Gravimeter Experiment. `Splice.csv` holds eight cards, each with a masked display difference and two reel-counter readings. We rebuild the edit: keep five cards, order them by signed gravity, map each card to a Moon rock and a NASA photo, then read five eight-digit blocks.

### 1. Identify the experiment
The PDF describes two vibrating strings in a heated assembly on a crewed lunar vehicle, with astronauts reading nine digits, the first seven being the gravimeter display. That is the Traverse Gravimeter Experiment. The TGE Final Report (April 1973), Table 11-1, lists each station's display difference and its signed gravity difference in milligals. The sign of the masked value belongs to the seven-digit display difference, not to the mGal figure, so a positive display can map to a negative gravity change. Source: `https://ntrs.nasa.gov/api/citations/19730015763`.

### 2. Decode the reel clocks
Reel counters wrap modulo 1,000,000, run at 18, 24, 25 or 30 counts per second, and one reel runs backward:

```text
counter = zero + rate * elapsed_seconds   (mod 1,000,000)
```

The astronaut's PILOT utterances, timestamped in the Apollo 17 Lunar Surface Journal, calibrate each reel. All PILOTs on one reel must give the same `zero`, which leaves exactly one rate per reel: Reel X at +25, Reel Y at -24. Searching the hour around each PILOT for the matching CUT counter recovers each card's spoken bag number. We read the astronaut's exact CUT line, since Houston miscopies some bags (bag 461 is repeated back as 561).

### 3. Select five cards and rocks
Station 8 and Station 9 each have two cards; we keep the larger absolute gravity, so J beats F and R beats B. Card V is the kilogram soil collection and is excluded. Sorting the five survivors from most negative to most positive mGal gives the order N, P, J, R, C. We follow the rock discussed at each CUT into the Lunar Sample Compendium.

### 4. Correct the one-card figure shift
The PDF says the printer ran one card ahead, so each card's FIG/VIEW describes the next rock in the ordered row, wrapping around. To get a rock's photo we read the preceding card's FIG/VIEW. In a caption, A is the first photo ID and B the second, in caption order.

| Card | Bag | Rock | FIG/VIEW (from previous card) | NASA photo |
|---|---|---|---|---|
| N | 503 | 72415 | 02/A (from C) | S73-27577 |
| P | 535 | 76215 | 11/A (from N) | S74-20758 |
| J | 464 | 78255 | 03/B (from P) | S73-15178 |
| R | 481 | 79175 | 01/B (from J) | S75-34268 |
| C | 461 | 74275 | 05/A (from R) | S73-16019 |

### Joining rule
Each block is the three-digit bag followed by the five digits after the hyphen in that card's S-series photo ID. The five blocks, in print order N, P, J, R, C, joined by `_`, form the flag.

![Reconstruction table: five cards in gravity order with bag, rock sample and NASA photo. | Laid out together, the rows give the five blocks that build the flag.](../assets/OSINT - Dead Weight/01-final-reconstruction.png)

### Traps
- The sign in the mask is the display difference, not the signed mGal value.
- Keep J at Station 8 and R at Station 9; V is the excluded kilogram soil, not a rock.
- Read the astronaut's exact CUT words; nearby commentary miscopies some bag numbers.
- The 78255 caption abbreviates its second photo as `178`; expand it to S73-15178 using the shared prefix.
