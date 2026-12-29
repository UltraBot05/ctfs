# The Shifting Transmission
category: Cryptography
points: 150
author: 4N5H-007
file: The_Shifting_Transmission.avi
flag: BYPASS_CTF{ashes_remember_every_footstep_through_the_snow}
full: writeup/The_Shifting_Transmission_writeup.txt

## Description
After the outbreak, the relay operators abandoned their last communication station.

Ten damaged transmission exposures remain in a recovered recording. Their order has been lost, some orientations are uncertain, and most of their symbols are missing.

The archive preserves one final encrypted transmission. Reassemble the relay's changing key and recover what the survivors were trying to say.

Everything you need is inside the video.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The AVI is a normal Motion JPEG file (720x405, 12 fps, 780 frames) with nothing appended or embedded. The whole puzzle is shown on screen: three instruction screens, ten damaged and possibly rotated 5x5 letter grids, and a 40-letter ciphertext. The grids are row-shuffled copies of one keyed Polybius square. Because columns never move, the partial grids can be merged into the master square, which then decrypts the transmission.

### 1. Extract the frames and find the scenes
We dumped every frame with `ffmpeg -i The_Shifting_Transmission.avi f_%04d.png` and split them into scenes by the mean difference between small grayscale thumbnails of consecutive frames. This gave a title card, three instruction screens, ten exposures (G9, M1, W2, Q3, H5, K6, F2, B7, C3, D8) and the final transmission.

### 2. Read the rules
The instruction screens say:

- There are 10 exposures and 8 genuine states. Two exposures are corrupted. I and J share a cell.
- An amber notch marks the original top-left corner. If the notch is lost, the orientation must be inferred.
- State 1 is the keyed master. The first row walks down four times by swapping with the row below, then the new top row walks down three times. Columns never move.
- Each state enciphers five letters: move one row down and one column right, wrapping at the edges. After state 8 the cycle restarts.

The ciphertext is `QYUOY XOFOF ROXOG FXPSK NFYFO IFWCN KEUFU OVAKN` with word lengths 5-8-5-8-7-3-4, lowercase, joined with `_`.

### 3. State row orders
The adjacent swaps give these row orders (which master row sits in each state row):

| state | rows | state | rows |
|---|---|---|---|
| 1 | 0 1 2 3 4 | 5 | 1 2 3 4 0 |
| 2 | 1 0 2 3 4 | 6 | 2 1 3 4 0 |
| 3 | 1 2 0 3 4 | 7 | 2 3 1 4 0 |
| 4 | 1 2 3 0 4 | 8 | 2 3 4 1 0 |

### 4. Transcribe the exposures
We transcribed each grid with its notch corner. To avoid column errors, we measured the bright-pixel fraction of each of the 25 cells to get the filled-cell mask, then read each letter from a zoomed crop. Letters are always drawn upright, so a rotation only moves cell coordinates. A quarter turn clockwise maps `(r,c)` to `(c,4-r)`. A notch in the bottom-left needs one turn, and a lost notch means trying all four. Our transcription (`.` is blank, rows separated by `/`):

```
G9 (notch BL)   Z..W. / .E... / G...C / ..... / .B...
M1 (lost)       ..B.. / .R... / C.... / I...H / .....
W2 (lost)       ..... / ....N / ..... / ....L / ..XVK
Q3 (notch BL)   ...O. / ...T. / .X.V. / .P... / L....
H5 (lost)       ..B.. / ...A. / C..G. / .T..M / ...Z.
K6 (lost)       ...N. / ..... / ...C. / .E... / ..ZF.
F2 (notch BL)   .Z... / ..... / ...QP / ...D. / ...B.
B7 (lost)       ..... / M..I. / ..... / S.... / ..B.V
C3 (lost)       O.... / .E... / Z.... / ...V. / ...YN
D8 (notch TL)   ....Z / ....U / .V... / S.... / ....F
```

### 5. Rebuild the master by backtracking
A letter at oriented position `(i,c)` in state `s` fixes `master[row_order[s][i]][c]`. We searched over assignments of states 1 to 8 to distinct exposures and orientations, keeping only those where no cell holds two letters and no letter sits in two cells. Exactly one master fits:

```
N Y C I F
K V X M W
L A G H Z
B D Q E U
S R P T O
```

The mapping is state1=C3, state2=K6, state3=F2, state4=W2, state5=H5, state6=M1, state7=D8, state8=G9. Q3 and B7 are the corrupted exposures.

### 6. Decrypt
Encryption moves down one and right one, so decryption moves up one and left one inside the state used for that group.

```python
def decrypt(group, s):
    g = state(s); loc = {g[r][c]: (r, c) for r in range(5) for c in range(5)}
    return "".join(g[(loc[ch][0]-1) % 5][(loc[ch][1]-1) % 5] for ch in group)
```

The eight groups give `ASHESREMEMBEREVERYFOOTSTEPTHROUGHTHESNOW`. Splitting by 5-8-5-8-7-3-4 gives "ashes remember every footstep through the snow".

### Traps
- Coarse scene clustering merged different screens. One long text segment held the second instruction screen (the row sequence), and another hid exposure H5. Sampling several frames in every long segment found both.
- Eyeballed column positions were easy to get wrong by one. The per-cell pixel mask fixed this.
