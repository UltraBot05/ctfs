# Butter+Flyyy
category: Miscellaneous
points: 150
author: Jack Sparrow
file: butterflyy.zip
flag: BYPASS_CTF{YOu_GOt_FlaG}
full: writeup/teammate/Butter+Flyyy.txt

## Description
The cities went quiet long ago, but the birds never left.

Some say that wire once carried five voices, and each voice owned a single word. None of them ever spoke alone, and a thing said in the wrong order is only noise. Let them speak the way a man speaks when he vouches for himself, and the sky behind them will remember where each one stood.

But what sat on that wire was never only what the eye can see.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The zip holds five vertical image strips named `i.png`, `am.png`, `a.png`, `good.png` and `boy.png`. Put in the right order they form one photo of birds on two wires. The flag is hidden in the least significant bits of the joined image, and it crosses a strip boundary, so the order has to be right.

### 1. Order the strips
Each filename is one word, which matches "five voices, and each voice owned a single word". The way a man vouches for himself is "I am a good boy". Placing the strips left to right in that order gives one continuous picture, which confirms the order ("the sky behind them will remember where each one stood").

### 2. Read the LSBs
"Never only what the eye can see" points to hidden data. We joined the strips horizontally and read the lowest bit of every channel value, row by row, in R, G, B order, packing bits most significant first. The flag starts at byte 151302 of the bit stream.

```
parts = [np.array(Image.open(f"{n}.png").convert("RGB"))
         for n in ["i", "am", "a", "good", "boy"]]
img = np.hstack(parts)
data = np.packbits(img.reshape(-1) & 1).tobytes()
print(re.search(rb"BYPASS_CTF\{.*?\}", data).group().decode())
```

### Traps
- LSB extraction on single strips does not give the whole flag, because the message runs across a strip boundary.
