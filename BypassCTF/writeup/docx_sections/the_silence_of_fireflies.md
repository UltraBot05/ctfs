# The Silence of Fireflies
category: Forensics
points: 150
author: 4N5H-007
file: The_Silence_of_Fireflies.zip
flag: BYPASS_CTF{YOU_CAN_TRUST_SPECTRO}
full: writeup/The_Silence_of_Fireflies.txt

## Description
September 26, 2033 — Pittsburgh Quarantine Zone

A FEDRA patrol recovered a damaged radio receiver from an abandoned Firefly safehouse. Inside its memory were three fragments of a transmission intercepted hours before the entire outpost went silent.

The operator assigned to decipher the transmission reported success. Six hours later, his entire squad was found dead.

Among his belongings was a bloodstained page torn from his journal.

“They knew we were listening.”

The Fireflies were trying to tell us something. Find out what it was before another patrol is sent out.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The ZIP holds three mono WAVs, `Transmission_01.wav` to `Transmission_03.wav` (16-bit, 24 kHz). Joined in order, they carry a loud Morse message that is a decoy telling us not to trust our ears. The real message is drawn as text in the spectrogram above the Morse tone. Our script is `writeup/The_Silence_of_Fireflies.txt` (a Python file despite the extension). It needs NumPy and Pillow, decodes the Morse and writes the spectrogram PNG.

### 1. Join the three parts
The three WAVs are consecutive parts of one recording. A Morse character crosses a file boundary, so they have to be concatenated in numerical order before decoding.

### 2. Decode the Morse (decoy)
The tone is at 700 Hz with 70 ms dots and 210 ms dashes, and a gap of three units separates letters. One unit is 1,680 samples at 24 kHz, so we cut the signal into 1,680-sample blocks and called a block "on" when its standard deviation was above 2000.

```python
tones = samples.reshape(-1, 1680).std(axis=1) > 2000
```

Grouping on/off runs gives `BYPASS_CTF(D0NT_TRUST_Y0UR_34RS)`, "don't trust your ears". It is not the flag, but it points at the spectrogram.

### 3. Render the spectrogram
We took 1,536-sample (64 ms) Hann windows every 360 samples (15 ms), kept FFT bins 130 to 550 (about 2.0 to 8.6 kHz), put high frequencies at the top and scaled the log magnitude to 0..255.

```python
frames = sliding_window_view(samples, 1536)[::360]
band = abs(np.fft.rfft(frames * np.hanning(1536), axis=1))[:, 130:550].T[::-1]
img = np.clip((np.log10(1 + band) - 2.65) * 145, 0, 255)
```

### 4. Read the glyphs
The text above the Morse tone reads, over two rows:

```
BYPASSCTFYOUCANT
RUSTSPECTRO
```

We read this by eye from the image, not with OCR. The last T on the first row starts TRUST, so joining the rows gives BYPASS CTF / YOU CAN TRUST SPECTRO. The picture has no separators or braces, so we added the `BYPASS_CTF` prefix, braces and underscores between words.

### Traps
- The Morse decodes cleanly to a flag-shaped string. It is the decoy.
- The picture shows no underscores or braces. The F in CTF and the R in TRUST and SPECTRO look alike, so the spelling and word breaks come from context.
