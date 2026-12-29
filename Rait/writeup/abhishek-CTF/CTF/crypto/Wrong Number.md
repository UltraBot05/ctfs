# Wrong Number — Crypto / Image Puzzle Writeup
  
**Challenge:** Wrong Number  
**Category:** Crypto / Image Puzzle  


## reproduction
  
### Step 1 — Unzip the archive
  
Run these commands in the folder that contains `wrong-number.zip`:
  
```bash
unzip wrong-number.zip
```
  
You get:
  
```text
Crypto-Wrong_Number/
Crypto-Wrong_Number/brief.txt
Crypto-Wrong_Number/directory.txt
```
  
Check the number of entries:
  
```bash
wc -l Crypto-Wrong_Number/directory.txt
```
  
Expected:
  
```text
1077444 Crypto-Wrong_Number/directory.txt
```
  
### Step 2 — Install Python dependencies
  
```bash
python3 -m pip install numpy pillow
```
  
### Step 3 — Save the complete solver as `solve.py`
  
Place `solve.py` in the folder that contains `Crypto-Wrong_Number/` (or inside `Crypto-Wrong_Number/` itself — the script checks both locations):
  
```python
#!/usr/bin/env python3
from pathlib import Path
from PIL import Image, ImageFilter
import numpy as np
  
# Locate directory.txt whether run from the parent folder or from Crypto-Wrong_Number.
p = Path("directory.txt")
if not p.exists():
    p = Path("Crypto-Wrong_Number/directory.txt")
  
# 1) Decode each 9-digit line as three 3-digit decimal bytes: R, G, B.
arr = np.loadtxt(p, dtype=np.int64)
R = (arr // 1_000_000).astype(np.uint8)
G = ((arr // 1_000) % 1_000).astype(np.uint8)
B = (arr % 1_000).astype(np.uint8)
img = np.stack([R, G, B], axis=1).reshape(1038, 1038, 3)
assert img.shape == (1038, 1038, 3)
Image.fromarray(img, "RGB").save("image.png")
  
# 2) Return offsets read from the decoded panel:
#    (dx, dy), with +x = right and +y = down.
#    Ring buffer means circular shifts: np.roll.
offsets = {
    "R": (137, -293),
    "G": (-411, 267),
    "B": (446, 509),
}
  
shifted = []
for i, name in enumerate("RGB"):
    dx, dy = offsets[name]
    shifted.append(np.roll(img[:, :, i], shift=(dy, dx), axis=(0, 1)))
  
# 3) "An odd number of strikes leaves ink":
#    take the least-significant bit of each shifted channel and XOR them.
parity = ((shifted[0] & 1) ^ (shifted[1] & 1) ^ (shifted[2] & 1)).astype(np.uint8) * 255
bitimg = Image.fromarray(parity, "L")
bitimg.save("parity.png")
  
# 4) Wiring diagram transcribed from the decoded panel.
# maps[bay]: IN row in bay (1..6) -> OUT row in bay (1..6)
maps = {
    1: {1: 1, 2: 4, 3: 6, 4: 5, 5: 2, 6: 3},
    2: {1: 5, 2: 3, 3: 4, 4: 1, 5: 6, 6: 2},
    3: {1: 4, 2: 5, 3: 6, 4: 1, 5: 2, 6: 3},
    4: {1: 5, 2: 3, 3: 4, 4: 6, 5: 2, 6: 1},
    5: {1: 2, 2: 1, 3: 5, 4: 3, 5: 6, 6: 4},
    6: {1: 2, 2: 5, 3: 6, 4: 4, 5: 1, 6: 3},
}
  
# OUT labels top-to-bottom in each bay.
# Letter = OUT tray row A-F, digit = OUT tray column 1-6.
labels = {
    1: ["B6", "D1", "B5", "E3", "A4", "A2"],
    2: ["F2", "B1", "E1", "A5", "D3", "F4"],
    3: ["E4", "A3", "D2", "C6", "B4", "A1"],
    4: ["F3", "C1", "B3", "E5", "D4", "F1"],
    5: ["C2", "F6", "C3", "E6", "C5", "E2"],
    6: ["D6", "A6", "B2", "C4", "F5", "D5"],
}
  
# Dial beside each IN socket: number of clockwise 90-degree turns.
dials = {
    1: [1, 2, 2, 1, 3, 2],
    2: [0, 0, 1, 1, 0, 1],
    3: [1, 3, 1, 0, 2, 2],
    4: [1, 1, 0, 3, 0, 2],
    5: [3, 0, 3, 0, 1, 1],
    6: [0, 3, 2, 1, 3, 1],
}
  
W, H = bitimg.size
T = W // 6          # 1038 / 6 = 173-pixel tiles
out = Image.new("L", (W, H))
  
# 5) Cut the film into 6x6 tiles (IN sockets count across rows of six),
#    route IN -> OUT, rotate by dial * 90 degrees clockwise,
#    and paste into the OUT tray.
for n in range(1, 37):
    bay = (n - 1) // 6 + 1        # 1..6
    rin = (n - 1) % 6             # 0..5: column in the film row
  
    out_row = maps[bay][rin + 1]  # 1..6
    out_label = labels[bay][out_row - 1]
  
    tray_r = ord(out_label[0]) - ord("A")
    tray_c = int(out_label[1]) - 1
  
    src_r = bay - 1
    src_c = rin
  
    tile = bitimg.crop((
        src_c * T, src_r * T,
        (src_c + 1) * T, (src_r + 1) * T,
    ))
    d = dials[bay][rin]
  
    # PIL rotates counter-clockwise, so -90*d is clockwise.
    tile = tile.rotate(-90 * d, expand=False)
    out.paste(tile, (tray_c * T, tray_r * T))
  
# 6) Blur + threshold makes the recovered binary plate readable.
#    Use radius 5: radius 8 over-smooths the "t" into a "7".
clean = out.filter(ImageFilter.GaussianBlur(radius=5)).point(
    lambda value: 255 if value > 110 else 0
)
clean.save("flag.png")
out.save("plate.png")
  
print("Wrote image.png, parity.png, plate.png, flag.png")
```
  
### Step 4 — Run the solver
  
```bash
python3 solve.py
```
  
Expected output:
  
```text
Wrote image.png, parity.png, plate.png, flag.png
```
  
### Step 5 — View the recovered flag image
  
Open `flag.png`. It contains the text:
  
```text
RAITCTF{
th3_l4st_c4
ll_92d6bf}
```
  
Concatenate the lines:
  
```text
RAITCTF{th3_l4st_c4ll_92d6bf}
```
  
### Step 6 — Verify the final answer
  
```text
RAITCTF{th3_l4st_c4ll_92d6bf}
```
  
---