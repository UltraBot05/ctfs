# dead air
category: Hardware
points: 150
author: Jack Sparrow
file: handout (1).zip
flag: BYPASS_CTF{B4UD_R4T3_1S_NOT_G1V3N}
full: writeup/Dead_Air.txt

## Description
A dead drop radio was left recording on a rooftop antenna for one night. What came through was not voice. Someone -- or something -- was clocking out bits on a wire, in bursts, with long silences between them, the way a courier taps a line when they are not sure who else is listening.

The capture has two channels. One of them is the wire that matters. The other is just the city at night.

Nobody told you the speed of the line, the size of a packet, or how the bytes are scrambled. You have the raw transitions and nothing else. Figure out the rest from the shape of the signal itself.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The zip holds one file, `handout/capture.vcd`, with two signals: `d` (DATA) and `n` (NOISE). The DATA line is an 8N1 UART at an unstated baud rate. The bit period falls out of the edge timestamps, the bytes group into checksummed three-byte packets, and a simple per-byte transform hides the flag.

### 1. Find the bit period
The VCD uses 1 ps units. Every DATA edge lands on a multiple of the bit period, so the greatest common divisor of all edge timestamps gives it directly: 42,633,015 ps, which is 42.633015 microseconds or 23,456 baud.

```
bit_period = reduce(gcd, (t for t, _ in edges if t))
```

The NOISE channel is ignored.

### 2. Decode the UART frames
The line idles high. For each falling edge, check that the stop bit (9.5 bit periods later) is high, then sample the centre of each of the eight data cells, least significant bit first. This yields 144 bytes.

### 3. Filter the packets
The 144 bytes split into 48 packets of three bytes: sequence, value, check. In 34 packets the first two bytes XOR to the third, and those packets carry sequence numbers 0 to 33, each exactly once. The other 14 packets are discarded. Sort the good ones by sequence number.

### 4. Undo the scrambling
For each value, XOR with `(0x37 + seq) mod 256`, then swap the high and low nibbles. We found this transform by testing simple byte operations until the first bytes read `BYPASS_CTF{`, then checked that the whole result was printable and closed with `}`.

```
flag = bytes(swap_nibbles(payload[i] ^ ((0x37 + i) & 255))
             for i in range(len(payload)))
```

The full standard-library solver is `solve_dead_air.py`, which reads the zip directly.

### Traps
- Fourteen of the 48 packets fail the XOR check and are decoys. Only the 34 valid packets form a clean 0 to 33 sequence.
