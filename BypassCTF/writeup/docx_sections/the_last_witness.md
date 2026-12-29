# The Last Witness
category: Hardware
points: 250
author: jasuskixd
file: The_Last_Witness.zip
flag: BYPASS_CTF{9a549df95f703b1ba88fcc1f1137edc48697ca629dc99dc12a2ce4c726b2729f}
full: writeup/teammate/The Last Witness.txt

## Description
Twenty years after the outbreak, a recorder recovered from a sealed FEDRA research station still holds its final testimony. Its battered 8051 controller has outlasted its creators. Recover the last surviving record.

Flag format: BYPASS_CTF{sha256_digest}

## Solution
### Overview
The zip holds a netlist (`board.net`), a scrambled 8051 ROM dump (`reader.bin`), two probe tables (`continuity.csv`, `code-probe.csv`), two logic captures (`scope-1.vcd`, `scope-2.vcd`), `submission.txt` and `SHA256SUMS.txt`. Each capture contains a short I2C matrix scan followed by serial frames, and each serial byte is an XOR of rotated RAM bytes. We unscrambled the ROM, solved the RAM contents over GF(2), decoded the ADC samples the firmware stored, and hashed the latest complete sample groups as `submission.txt` specifies.

The solver is the write-up file itself, `The Last Witness.txt`. Run `python -I "The Last Witness.txt"` beside the unchanged zip. It uses only the standard library.

### 1. Decode the captures
`board.net` shows two PCF8574 expanders on the matrix bus and a separate `LINE_TX` pin. The first 6 ms of each capture are the matrix scan: 19 I2C transactions of address, ACK, data, ACK and stop. The rows sent to address 0x43 give eight column bytes per capture.

The rest is inverted serial data at a drifting rate: a start bit, 9 data bits LSB first and two idle bits. Re-estimate the bit period after each long pause from the short runs. The ninth bit marks a frame start. Keep frames that start with 0x1B7, are 16 words long and pass CRC16 (`binascii.crc_hqx`, init 0xFFFF). Each trace has 94 valid frames, 2 of them metadata (a commit bitmap and an extra D2 record), and 85 distinct data indices, 7 of which have two conflicting copies.

### 2. Put the ROM in logical order
The continuity and code-probe tables give the address and data pin wiring of `reader.bin`, with a few unknown pins. Trying every assignment of the unknowns leaves six candidate wirings. The commit marker read at 0x0665 and the write routine at 0x0500 fix the first table bank. Only one remaining bank produces RAM equations that agree with both captures.

### 3. Solve RAM over GF(2)
The firmware at 0x0692 and 0x0b00 builds each transmitted byte as the XOR of up to three RAM bytes, each rotated left. Which RAM bytes are used depends on the frame index and the matrix columns. Every output bit is one linear equation over the 8192 RAM bits. A disputed frame adds one selector variable that chooses between its two copies. Gaussian elimination reaches rank 8158 and leaves 48 bits unresolved, all in six RAM byte pairs that the device only reads combined (`low XOR rol(high, 1)`).

### 4. Recover the six paired readings
Each pair is part of an ADC word in the last sample of a group. For each pair, enumerate the 256 high bytes, rebuild the sample and compare its CRC8 (routine at 0x0480, init 0xA5, poly 7). The extra D2 record (routine at 0x0c00) stores carry-folded sums of the pairs, and only one combination fits all three D2 checks. After restoring RAM, the solver replays every data frame and the commit bitmap as a check.

### 5. Decode the samples and hash
Records live in 64 slots of 16 bytes, with serial `n` in slot `(29n + 19) mod 64`. The timer interrupt at 0x0200 resets the ADC history every eight samples. Reverse the table lookup at 0x026b, accumulate the deltas, and keep only complete committed groups from the latest generation.

The latest generation follows 254 and 255 and wraps to 0. Its four complete groups start at serials 65528, 0, 8 and 16, giving 32 rows of (serial, ADC0..ADC3, T1). The first row is (65528, 11766, 15030, 16162, 20825, 4557). Pack each row as six little-endian 16-bit words, giving 384 bytes, and take SHA-256.

### Traps
- The serial rate drifts. A fixed bit period gives framing errors, so re-fit it after each long gap.
- Conflicting frame copies must both be kept until the linear system shows which one is consistent.
- The carry from `ADD A,R4` survives the `MOVC` and XORs and is consumed by `ADDC A,R4` at 0x027a. Dropping it corrupts the high ADC bytes.
- The group after serial 16 has only three current samples and is excluded.
