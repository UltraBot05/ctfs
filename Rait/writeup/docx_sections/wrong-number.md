# Wrong Number
category: Cryptography
board: Crypto
points: 200
author:
file: wrong-number.zip
flag: RAITCTF{th3_l4st_c4ll_92d6bf}

## Description
The handout is wrong-number.zip, which unpacks to a brief.txt and a large directory.txt. directory.txt holds over a million lines, each a nine-digit number. The brief frames the puzzle as a telephone exchange with trays, bays, and return lines, and the task is to reassemble a scrambled image and read the flag off it.

## Solution
### Overview
Each nine-digit line in directory.txt is three decimal bytes, R, G, and B, so the file decodes to a 1038 by 1038 RGB image. The image is scrambled in three independent ways: each color channel is shifted by its own offset, the result is folded into a parity bit per pixel, and the pixels are cut into a 6 by 6 grid whose tiles are routed and rotated. Undoing all three in order prints the flag.

### 1. Rebuild the image
We read directory.txt as integers and split each nine-digit value RRRGGGBBB into three bytes.

```python
R = (arr // 1_000_000)
G = (arr // 1_000) % 1_000
B = arr % 1_000
img = stack([R, G, B]).reshape(1038, 1038, 3)
```

### 2. Undo the channel shifts
The decoded panel gives a return offset for each channel, applied as a circular shift with both an x and a y component. We roll each channel by its own offset to line the channels back up.

### 3. Collapse to parity
The brief's rule that an odd number of strikes leaves ink means we take the least significant bit of each shifted channel and XOR the three together. That gives a one-bit-per-pixel image of the scrambled plate.

### 4. Route and rotate the tiles
The 1038-pixel image splits into a 6 by 6 grid of 173-pixel tiles. The decoded panel transcribes, for each bay, a wiring map from input row to output row, the output tray label for each row, and a dial giving the number of clockwise 90-degree turns. We cut each tile, route it from its input socket to its output tray, rotate it by the dial, and paste it into place.

### 5. Clean and read the flag
A Gaussian blur of radius 5 followed by a threshold makes the recovered binary plate readable. Radius 5 matters here, since radius 8 over-smooths the t into a 7.

![The solver summary: RRRGGGBBB directory source, 1038x1038 RGB image, 6x6 grid, per-channel return offsets, gaussian blur, and the recovered text blocks. | The reassembled plate reads as three short lines that join into the flag.](../assets/Cryp - Wrong Number/01-flag.jpeg)

### Traps
- The blur radius is a real knob. Radius 8 over-smooths the t into a 7 and gives the wrong flag text.
- All three scramblings have to be undone in the right order. Skipping the per-channel shift before the parity XOR produces noise.
