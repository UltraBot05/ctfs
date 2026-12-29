# Sanity Check
category: Sanity
points: 101
author: jasuskixd
file: none
flag: BYPASS_CTF{sanity_445ef0019fdabf189bbf7632e6b12dd1865ec9ed290fdd37}
full: writeup/teammate/BYPASS CTF Sanity Check writeup.txt

## Description
SANITY is supposed to be easy ig? is it really xD

Lemme Try -> https://bypassctf.isdf.tech/play/sanity

## Solution
### Overview
Sanity Check is a browser game with two stages: a password game, then a final called "Split attention". The final mixes a memory task with timed arrow prompts, down to 1.05 seconds per arrow. Everything needed to answer is on the page as plain text, so we cleared it with a short DevTools console script that reads the prompts and clicks the page's own buttons. The organisers allowed AI use, and an AI assistant wrote and ran the script in the browser. The full script is in `writeup/teammate/BYPASS CTF Sanity Check writeup.txt`.

### 1. The password game
This stage was cleared live and our write-up does not record the steps. The page code includes a chess position, the day's NYT Wordle, Morse code and a target mini-game.

### 2. Learn the final stage
Each of three rounds has three steps. Numbered tiles appear on a 3x3 grid and disappear. Arrows then appear one at a time with a prompt such as "Turn left 90°", and you press the direction the arrow would face after that turn. Finally the blank grid returns with a label such as "Rotate 90° counterclockwise", and you tap where each tile moved to, in order. One mistake costs a life and restarts the round, and there are two lives.

| Round | Tiles | Look time | Arrows | Time per arrow | Recall time | Recall order |
|---|---|---|---|---|---|---|
| 1 | 5 | 5.5 s | 6 | 1.55 s | 8.5 s | First to last |
| 2 | 6 | 5.0 s | 8 | 1.25 s | 8.0 s | First to last |
| 3 | 7 | 4.5 s | 10 | 1.05 s | 7.5 s | Last to first |

### 3. Take the labels from the bundle
The JavaScript bundle `/sanity/assets/index-D-AVC-ZP.js` holds both label lists in order of clockwise quarter turns. Arrow prompts are Follow, Turn right 90°, Opposite, Turn left 90°. Grid labels are No rotation, Rotate 90° clockwise, Rotate 180°, Rotate 90° counterclockwise. The prompt sits in `.finale .stage h2`, the arrow in `.signal`, the answer buttons in `.pad button` and the tiles in `.matrix button`.

### Arrow rule
Number the directions up 0, right 1, down 2, left 3.

```
answer = (arrow + turns) mod 4
```

Both the arrow and the prompt are counted in clockwise quarter turns, so the answer is their sum.

### Grid rotation rule
Number the tiles 0 to 8 from the top left. One clockwise quarter turn moves tile t to:

```
new = 3 * (t mod 3) + 2 - floor(t / 3)
```

Apply it once per quarter turn. Reverse the path first when the round asks for last to first.

### 4. Run the script
Open the Split attention stage, paste the script into the console, and click each Start round button with the tab in front, since background tabs slow timers. A `MutationObserver` stores the path during the look step, answers each arrow after 150 ms, and taps the rotated path with 350 ms gaps. In round 3 the path 4-5-1-9-6-2-7, reversed and turned 90° counterclockwise, became 9-4-2-3-7-5-8, which the game accepted. All three rounds were cleared with one life left, and the win screen showed the flag. The script in our write-up is a tidied copy of the one used in the run. The tidied copy was not run on the live challenge, but it won 60 of 60 games on a simulated copy of the final stage.

### Traps
- Our first attempt lost a life in round 1 because the script's prompt list came from a local practice copy without "Follow". Take the full label list from the bundle before starting.
