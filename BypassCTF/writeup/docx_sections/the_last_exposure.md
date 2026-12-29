# The Last Exposure
category: Steganography
points: 100
author: 4N5H-007
file: The_Last_Exposure.zip
flag: BYPASS_CTF{th3_c4m3r4_n3v3r_bl1nk3d}
full: writeup/The_Last_Exposure.txt

## Description
Long after the infected breached the quarantine zone, Camera 07 was still recording.

Forty seconds of footage survived the collapse. An empty corridor, flickering lights, and a silence broken only by the failing recorder.

The archived transmission is fragmented, corrupted, and contaminated with false records. Somewhere within the footage, the original message remains intact.

The camera never blinked. But something between its memories changed.

Recover the authentic transmission.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The zip holds `footage.avi`, a fake CCTV clip. Twenty corridor frames are replays of earlier frames, brightened by exactly +4 grey levels in the shape of some text. Each hidden text is one block of a small hash chain. Most blocks are decoys, and only one five-block chain runs from the start tag to the end tag. Its data fields spell the flag. Our scripts (`reveal.py`, `chain.py`) are in `writeup/The_Last_Exposure.txt` and need numpy, Pillow and ffmpeg.

### 1. Inspect the video
`ffprobe footage.avi` shows raw video, 480x270, `pal8` with a plain greyscale palette, 960 frames at 24 fps. Nothing is compressed, so small pixel changes survive. We decoded it with ffmpeg to raw RGB and kept one channel.

### 2. Read the rules
Frames 0 to 71 are a title screen, "QZ-07 / DVR RECOVERY", with these lines:

- `SAME CAP-ID = SAME EXPOSURE` and `CLOCK IS PLAYBACK TIME`
- `START TAG: 9f07be62` and `ARCHIVE BLOCK COUNT: 05`
- `TAG = SHA256(PREV||NN||DATA)[0:8]`, with NN as two decimal digits

Frames 900 to 959 are an audit screen with `EXPECTED END TAG: 61c61436`. Frames 72 to 899 show the corridor with a HUD bar `CAM 07 CAP <id> REC <time>`.

### 3. Find the replayed frames
On a normal frame, the CAP id is 1000 plus the frame number. A frame whose CAP id is different is a replay of frame `CAP - 1000`. We read the four CAP digits on every frame by template matching. Each digit template is the median of all frames that should show that digit, so the few replays cannot spoil it. This found 20 replays. Looking for frames that differ from their neighbours misses some, for example frame 568.

### 4. Reveal the hidden text
For a replay P of exposure E, subtract the original above the HUD bar:

```
mask = g[p, :240].astype(int) - g[e, :240] == 4
```

Every difference is 0 or exactly 4. The 4s form text such as `SEQ 03/05`, `PREV 84437af6`, `NEXT 8238ab5a`, `DATA n3v3r_`. We saved each mask as an image and typed out the 20 blocks.

### Tag rule

```
NEXT == sha256(f"{PREV}|{NN}|{DATA}".encode()).hexdigest()[:8]
```

The `||` on the title screen turned out to mean joining the three fields with a `|` character, which is the layout that reproduces the printed tags.

### 5. Verify the chain
A depth-first walk from `9f07be62` through SEQ 01 to 05, requiring each PREV to equal the previous NEXT and each NEXT to match the hash, reaches `61c61436` along exactly one path: frames 249, 568, 149, 762, 414. Joining their DATA fields gives the flag.

### Traps
- Many decoy blocks hash correctly and link for a few steps. Frame 375 (`4lw4ys_`) leads to `w4tch1ng` and stops. Frames 858 and 251 each hold a `}` but end on `a769b943` and `28aba32f`, not the audit tag.
- Do not pick blocks because the sentence reads well. Check every link, including the end tag.
- Leave the HUD bar out of the subtraction, since the clocks differ.
