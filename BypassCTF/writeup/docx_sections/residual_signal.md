# Residual Signal
category: Miscellaneous
points: 250
author: devjr
file: none
flag: BYPASS_CTF{DUSK_F4LLS_TW1CE}
full: writeup/Residual_Signal_Writeup.txt

## Description
Scroll UP/DOWN

## Solution
### Overview
There was no attachment. The event homepage had a custom scrollbar whose texture, `streak.png`, is the real challenge file. Its PNG metadata gives the rules for a 2-bit LSB message in the blue channel. That message gives the rules for a second, harder LSB layer, which decodes to a scrambled WAV file. Reordering the WAV and drawing its spectrogram shows the flag.

### 1. Find the image
The homepage at `https://bypassctf.isdf.tech/` loads `/art/rail.css` and `/event-2612/rail.js`. The CSS draws `/art/streak.png` behind the scrollbar and clips it with a `--fill` variable that the script sets from scroll progress, so scrolling reveals the image. We downloaded `https://bypassctf.isdf.tech/art/streak.png` directly. It is a 32 x 8192 RGBA PNG. A screenshot would destroy the hidden bits.

### 2. Read the metadata and decode the ledger
Pillow shows a `Description` text field (`im.info["Description"]`). Its lines translate to: rows 0 to 127, start top-left, read left to right row by row, include transparent pixels, blue channel, lowest two bits, four 2-bit symbols per byte, most significant pair first.

```
ledger = unpack_symbols(a[:128, :, 2].ravel() & 3)   # 1024 bytes
value  = (s0 << 6) | (s1 << 4) | (s2 << 2) | s3
```

The output starts with `FEDRA / QZ 26 / 03:17`, which confirms the reading.

### 3. Decode the second layer
The ledger describes rows 128 onward:

- For each row, the start column is the sum of the row's 32 alpha values mod 32.
- Walk right on even rows and left on odd rows, wrapping, 32 pixels per row.
- Take the low two bits from R, G, B in turn, one channel per pixel. The cycle never resets between rows.
- Pack four symbols per byte as before.
- Undo a running difference: clear byte = wire byte minus previous wire byte, mod 256, with the first previous value 73.

```
start = int(a[y, :, 3].sum()) % 32
x = (start + direction * j) % 32
symbols.append(int(a[y, x, len(symbols) % 3]) & 3)
clear = bytes((c - p) % 256 for c, p in zip(wire, bytes([73]) + wire))
```

The ledger gives checks: the first eight wire bytes are `9b e0 2c 6d c6 e6 1f 3f`, the clear text begins `RELAY`, and its CRC32 is `4E82E224`. All three matched.

### 4. Rebuild the WAV
The clear text opens with another note. Skip 340 bytes and keep the next 44 as a RIFF/WAVE header. The remaining 64128 bytes are 16 chunks of 4008 bytes, listed in tape order with seat numbers `07 02 13 05 00 11 04 15 08 01 12 03 14 06 09 10`. Put each chunk at its seat, reverse the chunks with odd seat numbers, then interleave one byte from seat 0 to seat 15 in turn.

```
for seat, chunk in zip(seat_order, chunks):
    seats[seat] = chunk[::-1] if seat % 2 else chunk
samples = np.array(seats).T.flatten()
```

With the header in front, the file's CRC32 is `CCE47224`, as the note says.

### 5. Read the spectrogram
The WAV is 8-bit unsigned mono at 8000 Hz. We used the stated settings: Hann window 256, hop 128, time left to right, low frequencies at the bottom. The spectrogram shows a Firefly symbol and the flag in plain text. The full script is in `writeup/Residual_Signal_Writeup.txt`.

### Traps
- The challenge page itself held nothing. The hint pointed at the homepage scrollbar.
- The difference is taken against the previous wire byte, not the previous decoded byte.
- 8-bit WAV samples are centred at 128. Subtract 128 before the FFT.
