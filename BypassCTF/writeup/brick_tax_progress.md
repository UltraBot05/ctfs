# The Brick Tax — progress

## Solved so far
- PNG 2118x2118 RGB. No metadata/trailing. LSB identical across RGB (even channel offsets).
- Data hidden in 6x6 "brick" grid (353x353 bricks, 353 prime). Each brick uniform offset.
- Two 2-bit layers: u=(G-R)/2, v=(G-B)/2, each 0..3, individually random (shares).
- 4 "registration marks" = out-of-range bricks:
  - u: val -1 @(bx5,by68), val -2 @(bx347,by68)
  - v: val -1 @(bx73,by301), val -2 @(bx279,by199)
- Alignment: affine map mod 353 from u-frame to v-frame.
  Marks fix first column (238,266). Brute-forced shear -> (m00,m01,m10,m11)=(238,19,266,303).
  chi2 spike 1758 (vs ~15 noise). t0,t1 from mark P1(5,68)->Q1(73,301).
- SECRET = (um != val_aligned) binary -> reveals "WALL SURVEY" text + 10x10 grid of 24x24 stones
  at rows72:312, cols56:296.

## Spec text (the wall survey)
WALL SURVEY: 10X10 STONES, 24X24 EACH
LOCAL INK PERMUTATION AND DIHEDRAL ROTATION
CORNERS CW FROM TL: 3,2,1,0 AT INSET 1
N,W,S,E EDGE DOTS 4:18 / H15,11 EVEN / LSB
UP TO 2 DAMAGE / SEAM INDEX INTO CODEBOOK
0,3,5,6,8,11,13,14,17
0 OUTSIDE / INTERNAL SEAMS EQUAL
CORE 16X16 AT 4,4 / QUADS MSB FIRST
SERIAL U16 / 4 COST U16 BE / S4 RECEIPT B
WALL ORDER / FIRST U16 BE RECEIPT LENGTH

## TODO
- Decode 10x10 stones per spec -> U16 serial stream -> receipt (flag BYPASS_CTF{...}).

## Artifacts (scratchpad)
- um.npy, val_aligned.npy (aligned 2-bit layers, 353x353)
- gridU/gridV/gridD.npy (stone region 240x240), stones.npy (10x10x24x24 binary diff)
