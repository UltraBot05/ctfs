# Residual Signal

**Category:** Miscellaneous (stego) · **Points:** 250 · **Author:** devjr
**File:** `streak.png` (not attached to the challenge; we pulled it off the event site)
**Flag:** `BYPASS_CTF{DUSK_F4LLS_TW1CE}`

## Intro

The entire challenge description was "Scroll UP/DOWN." The challenge page had no attachment, no link, and nothing hidden in the CTFd modal, the API responses, or the page audio. So the first real task was finding the file at all.

## Finding the file

We stopped poking at the challenge page and looked at the event homepage, `https://bypassctf.isdf.tech/`, because it has a custom vertical scrollbar. Its source pulls in two assets we had not seen anywhere else:

- `/art/rail.css`
- `/event-2612/rail.js`

Reading the stylesheet instead of scanning the JavaScript for a flag string is what found the file. The rule that matters is:

> `#rail::after{ clip-path:inset(0 0 calc(100% - var(--fill,0%)) 0) }`

with `#rail::after` drawing `/art/streak.png` as its background. `rail.js` only computes scroll progress and writes it into `--fill`, so scrolling the page slowly uncovers more of that image. The scrollbar texture was the challenge file.

`streak.png` is a 32 by 8192 RGBA PNG squeezed into an 18 pixel wide scrollbar. We downloaded it directly rather than screenshotting it. A screenshot would have resampled the pixels and thrown away both the low-bit data and the PNG metadata.

One snag worth noting: the site sits behind Cloudflare, so a bare `curl` with no browser User-Agent gets the "Just a moment" page instead of the file. A normal browser request returns the real 735859 byte PNG.

## Layer one: the ledger

Opening the PNG in Pillow exposes a text field named `Description`:

> QZ 26 / mortuary ledger
> Only the first 128 floors kept the old watch.
> Start northwest. Every sunrise, west to east. Descend one floor.
> Even the invisible stand roll call.
> Of red, green and blue, the shortest wavelength speaks.
> Only the two lightest weights on its eight-place scale survive.
> Four in a file. Weights fall with every step. First to last, 64 to 1.
> The gate reads FEDRA. The rest is in the ledger.

It reads like a story, but every line is an instruction. The first 128 floors are rows 0 to 127. "Start northwest, west to east" is reading left to right, row by row. "Even the invisible stand roll call" means transparent pixels count, so we read the raw channel and ignore alpha. "The shortest wavelength" is the blue channel. "The two lightest weights" are the low two bits of each byte. "Four in a file, 64 to 1" packs four 2-bit symbols into one byte, most significant pair first: `(a<<6)|(b<<4)|(c<<2)|d`.

The first 128 rows hold 128 x 32 = 4096 pixels, so this recovers 1024 bytes. The decoded block starts `FEDRA / QZ 26 / 03:17`, which told us the reading was right.

## Layer two: the wire

The ledger then describes a second pass, from row 128 on, with a different pixel order:

> At the start of EACH floor, add every opacity reading on that floor.
> The remainder after full laps of 32 is the sentry's first post.
> West is zero. Walk east on even floors, west on odd ones.
> The receiver remembers the last WIRE octet, even across floors.
> It remembered 73 before the first arrival.

For each row we sum the alpha of its 32 pixels and take that modulo 32 to get the starting column. Even rows walk right, odd rows walk left, both wrapping at the edges. The channel now rotates red, green, blue, one per pixel, and the cycle never resets at a row boundary. We pack four symbols per byte as before, which gives the "wire" stream.

The wire stream is differentially encoded. Each clear byte is the current wire byte minus the previous wire byte, modulo 256, and the previous value starts at 73. The detail that cost us time: it is the previous *wire* byte, not the previous decoded byte. Get that wrong and the first byte looks fine while everything after it drifts.

The ledger hands you two checks, which is how we knew the decode was exact:

> WIRE / first eight / 9b e0 2c 6d c6 e6 1f 3f
> CLEAR / begins RELAY
> CLEAR / CRC32 / 4E82E224

Our wire bytes matched, the clear stream started `RELAY`, and its CRC32 over 64512 bytes was `0x4E82E224`.

## Rebuilding the tape

The clear stream opens with one more set of instructions:

> RELAY 9 / choir
> Skip 340 octets. Keep the next 44 intact.
> 16 equal takes. Seat numbers in tape order:
> 07 02 13 05 00 11 04 15 08 01 12 03 14 06 09 10
> Odd SEATS sang backwards. One beat from each, seats 00 to 15, repeat.
> Tape CRC32 CCE47224
> HANN 256 / stride 128 / low notes below / time east.

After the first 340 bytes, the next 44 bytes are a normal RIFF/WAVE header. The remaining 64128 bytes are audio, stored as 16 chunks of 4008 bytes in the wrong order. The seat list is the permutation: chunk 0 in tape order goes to seat 7, chunk 1 to seat 2, and so on. Every chunk sitting in an odd seat is reversed. Then the chunks interleave one byte at a time across seats 0 to 15, so the seat layout becomes a transpose. Prepend the 44 byte header and the file is whole. Its CRC32 is `0xCCE47224`, the second value the ledger gave us.

## Reading the spectrogram

The tape is 8-bit unsigned mono PCM at 8000 Hz, and the relay even states the spectrogram settings: a 256-sample Hann window, 128-sample hop, low frequencies at the bottom, time running left to right. A short-time Fourier transform with those settings draws a Firefly emblem and the flag in plain text:

`BYPASS_CTF{DUSK_F4LLS_TW1CE}`

## Traps

A few things that bit us, or would bite anyone:

- The file is not on the challenge page. It is the homepage scrollbar texture, and you only find it by reading the CSS, not by searching scripts for a flag.
- Download the PNG, do not screenshot it. A screenshot resamples the image and destroys the low bits and the metadata.
- The layer-two differential subtracts the previous wire byte, seeded at 73, not the previous decoded byte.
- The red, green, blue channel cycle in layer two runs continuously and does not restart at each row.
- Odd-numbered seats are reversed before the interleave. The two CRC32 values are the only feedback that every one of these steps is right, so lean on them.

## TL;DR

The homepage scrollbar is a 32x8192 PNG whose `Description` metadata is a set of instructions. Read the first 128 rows (blue channel, low two bits, four symbols per byte) for a ledger, then rows 128 on (alpha-seeded serpentine order, rotating RGB channels, low two bits) for a wire stream. Undo the differential encoding (previous wire byte, start 73) to get a clear stream, carve out a 44-byte WAV header, reorder and reverse 16 audio chunks by their seat list, interleave, and read the flag off the spectrogram.

## Reproduce

1. Download the challenge file from `https://bypassctf.isdf.tech/art/streak.png`. Send a normal browser User-Agent so Cloudflare serves the real image, and confirm it is 32 x 8192 with a `Description` field.
2. Install the dependencies: Python 3, Pillow, NumPy.
3. Save the script below as `solve.py` next to the PNG and run `python solve.py streak.png`. On Windows, `python -X utf8 solve.py streak.png` avoids a console encoding error on the printed text. Nothing in the flag is hardcoded. The script recovers every byte from the image, checks both CRC32 values, writes `tape.wav`, and saves `spectrogram.png`. Open the spectrogram to read the flag.

## Full solver

```python
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

path = sys.argv[1] if len(sys.argv) > 1 else "streak.png"
im = Image.open(path)
print(im.info["Description"], "\n")
a = np.array(im.convert("RGBA"))
assert a.shape == (8192, 32, 4)

def unpack_symbols(symbols):
    assert len(symbols) % 4 == 0
    return bytes(
        (int(x[0]) << 6) | (int(x[1]) << 4) |
        (int(x[2]) << 2) | int(x[3])
        for x in np.asarray(symbols).reshape(-1, 4)
    )

# Stage 1: first 128 rows, blue channel, lowest two bits.
ledger = unpack_symbols(a[:128, :, 2].ravel() & 3)
assert ledger.startswith(b"FEDRA")
print(ledger.decode("ascii").strip(), "\n")

# Stage 2: alpha-seeded row traversal and rotating RGB channels.
symbols = []
for y in range(128, a.shape[0]):
    start = int(a[y, :, 3].sum()) % 32
    direction = 1 if y % 2 == 0 else -1
    for j in range(32):
        x = (start + direction * j) % 32
        channel = len(symbols) % 3
        symbols.append(int(a[y, x, channel]) & 3)

wire = unpack_symbols(symbols)
assert wire[:8].hex() == "9be02c6dc6e61f3f"

# Differential decoding, with previous WIRE byte initialized to 73.
clear = bytes(
    (current - previous) % 256
    for current, previous in zip(wire, bytes([73]) + wire)
)
assert clear.startswith(b"RELAY")
assert zlib.crc32(clear) == 0x4E82E224
print("CLEAR CRC32: 4E82E224 - verified")
print(clear[:340].decode("ascii").strip(), "\n")

# Stage 3: restore the WAV header and deinterleave the audio.
header = clear[340:384]
assert header[:4] == b"RIFF" and header[8:12] == b"WAVE"

chunks = np.frombuffer(clear[384:], dtype=np.uint8).reshape(16, -1)
seat_order = [7, 2, 13, 5, 0, 11, 4, 15,
              8, 1, 12, 3, 14, 6, 9, 10]
seats = [None] * 16
for seat, chunk in zip(seat_order, chunks):
    seats[seat] = chunk[::-1] if seat % 2 else chunk

samples = np.array(seats).T.flatten()
wav = header + samples.tobytes()
assert zlib.crc32(wav) == 0xCCE47224
Path("tape.wav").write_bytes(wav)
print("Tape CRC32: CCE47224 - verified")

# Stage 4: spectrogram. Unsigned 8-bit samples are centered at 128.
x = samples.astype(float) - 128
window = np.hanning(256)
spectrum = np.stack([
    np.abs(np.fft.rfft(x[i:i+256] * window))
    for i in range(0, len(x)-255, 128)
], axis=1)

# Contrast stretch log magnitudes for a readable image.
db = 20 * np.log10(spectrum[:128] + 1)
lo = np.percentile(db, 35)
hi = np.percentile(db, 99.7)
normalized = np.clip((db - lo) / (hi - lo), 0, 1)

# Flip frequency axis so low frequencies appear at the bottom.
pic = Image.fromarray(np.uint8(normalized[::-1] * 255))
pic = pic.resize((pic.width * 2, pic.height * 3))
pic.save("spectrogram.png")
print("Created spectrogram.png - open it to read the flag.")
```
