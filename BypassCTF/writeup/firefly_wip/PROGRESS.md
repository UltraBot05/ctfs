# Firefly Radio Silence (150) — ✅ SOLVED

**FLAG: `BYPASS_CTF{7h3_57471c_l34rn3d_70_51n9}`**

All 3 stages + 32 inner chain records + terminal flag recovered and verified.
Full writeup: ../Firefly_Radio_Silence_Writeup.txt
All solvers: solve_p1.py..solve_p32.py (run: `python -I`), chained by drv.py.

---

Flag format: BYPASS_CTF{...}. This was a deep multi-stage nest.

## STAGE 1 — OUTER WAV (SOLVED, verified) — stage1_outer_solver.py
`Firefly_Radio_Silence.wav` RIFF has extra chunks `bCFG` (JSON) + `bDAT` (encrypted).
- Stereo = unknown **integer 2x2 mix** of [source, interference] + noise. bCFG.calibration gives
  pre-mix pairs for first 96 frames -> solve M = [[3,-2],[1,4]], invert, recover **source** channel.
- 16 bursts, 8 modulation templates (FSK/QAM/WALSH/PPM/MULTI/PWM/PSK/CHIRP), amplitude 1600.
  Per burst: 16 symbols = 4 training labels [0,3,5,10] + 12 data nibbles (hi,lo). Detect each symbol
  by **nearest template** (min L2, NOT normalized corr — QAM energies vary). Solve affine label map
  (odd a,b mod 16) from training -> 6 data bytes/burst -> 96 bytes.
- token = **lowercase hex of the 96 bytes** (ASCII), 192 chars:
  `c3b996025a570f996654a76c42b5eabc9189c2266688dada24ec8132b9a5cd6105f5ecb20f7aabc8ca456b1112db7004d017189a5e630a87d34de2b7cb67e04c1a8f58ce890f0cb9e174bf5f3dc151b678b974862efb69b9a2c44595e01b7c1b`
- key=SHA256(token); keystream=HMAC-SHA256(key, nonce||u32be ctr); XOR bDAT; zlib inflate.
  plaintext SHA256 == 7e0c221a36ae7424140b37e1ab9b7aba8d944de5f988489180493370c37d7df1  **MATCH**.
  -> **inner_dispatch.wav** (4,997,326 bytes).

## STAGE 2 — INNER WAV (in progress) — stage2_dtmf_wip.py
inner_dispatch.wav RIFF chunks: fmt(stereo 8kHz), `nrly`(config), `data`(DTMF audio),
`nIDX`(config), `nARC`(encrypted archive). Two sub-problems:

### 2a. DTMF `data` -> "dispatch" (initial)
nrly: model NR2, pilot "0123456789ABCDEF", nominal 600, packet_samples [480,600], sync "DABCA1",
length_digits 3, line DTMF, fec "Hamming(7,4)/column/MSB",
packet "NR|idx:u8|total:u8|stream_crc:u32be|len:u8|data|crc:u32be", stream zlib.
PROGRESS:
- **Custom tone grid** (not ITU): low=[678,750,834,918], high=[1178,1302,1442,1594].
- Silence gaps split the audio into: 1 short **pilot** seg (160-10080, ~16 sym) + **8 packets**
  (~53840 samp, ~97 sym each; seg7 shorter ~32160). Gap list in stage2 script.
- Symbol lengths are 480 or 600 samples; DP / run-length segmentation both work on data segs.
- **BLOCKER**: symbol -> nibble label mapping. Assuming nibble = low*4+high does NOT yield the
  "DABCA1" sync, and the pilot does NOT decode to 16 distinct tone-pairs (e.g. (2,0) repeats 4x),
  so "pilot=0123456789ABCDEF" is likely just the alphabet, not a calibration preamble. Need to
  nail (low,high)->nibble (maybe high*4+low, gray code, or derive by brute-forcing which mapping
  makes each packet's trailing u32be CRC check out), then Hamming(7,4) decode, parse packets,
  reassemble by idx/total, zlib inflate -> dispatch string.

### 2b. nARC -> 17 records -> flag
nIDX: edition 4, count 17.
- transport: nARC bytes as little-endian u16 samples, take **low nibble of each, high nibble first**,
  rebuild stream of [u32le length | ciphertext] records; inflate "NRC4"; repeated [u32le len|UTF-8 JSON].
- per record n (1-based): keystream = SHAKE256("QB" ASCII || u32be(n) || previous_UTF8); XOR; inflate zlib.
  previous for n=1 = **dispatch** (from 2a); for n>1 = canonical record answers joined by LF.
- Each of 17 records is its own puzzle (expect Emergency-Interlock-style). terminal = UTF-8 flag.

## Files
- stage1_outer_solver.py : run with the original outer wav -> prints token, writes inner wav. VERIFIED.
- inner_dispatch.wav      : decrypted stage-1 output (the stage-2 target).
- stage2_dtmf_wip.py      : DTMF exploration (tones/gaps/segmentation done; mapping unsolved).

## UPDATE 2 — DTMF segmentation solved, FEC framing not yet validated
- Confirmed inner `data` is DTMF (full spectrogram = 2 tone bands, no hidden text).
- Silence-gap split -> pilot(17 sym) + 8 packets. **ML DP segmentation** (maximize captured tone
  energy, lengths {480,600}; stage2_dtmf_segmentation.py) gives a CONSISTENT **97 symbols/packet**
  (pkt7 shorter = 58). 97 = 6 (sync "DABCA1") + 91 = 7x13 -> fits "Hamming(7,4)/column" (7 symbols
  -> 2 bytes -> 26-byte packets = NR+idx+total+crc32+len+13 data+crc32).
- TRIED & FAILED to validate:
  - packet magic "NR" not found under any {perm_low x perm_high x hi/lo-nibble x bitorder x
    colrev x nibble-pack x skip 0/6} (stage2_fec_brute.py, ~9k configs) -> model/decode still off.
  - No constant columns across the 7 aligned 97-sym packets -> per-packet symbol PHASE differs
    (segment start from gap not landing on symbol 0 consistently) OR residual tone-detect errors.
  - Pilot does NOT decode to 16 distinct tone-pairs, so pilot!="0123456789ABCDEF" preamble; the
    tone->nibble mapping must come from the CRC, which hasn't validated yet.
- LIKELY remaining issue: exact per-packet symbol phase / a few tone-detection errors, and/or the
  precise "column/MSB" Hamming framing (block shape, bit order). Once ONE packet's trailing CRC32
  validates, the mapping+framing are pinned and all 8 packets -> zlib -> dispatch.
- THEN: nARC transport (u16le low-nibble, high-first -> [u32le len|ct], zlib) -> 17 records;
  per record XOR SHAKE256("QB"||u32be(seq)||previous) + zlib; previous[1]=dispatch. terminal=flag.

## Tone grid (measured): low 678/750/834/918, high 1178/1302/1442/1594 Hz. SR 8000, 2ch.

## UPDATE 3 — STAGE 2 AUDIO FULLY SOLVED (advisor cracked it)
KEY INSIGHTS that unlocked it:
- Tones are STANDARD DTMF x0.975 speed; but mapping is NOT keypad — it's PERMUTED, taught by pilot.
- **SIDE CHANNEL**: audio is mid/side mix. Decode S = ch0 - ch1 (loud ch0 is a DECOY).
- Pilot on S decodes to literal 0123456789ABCDEF -> permuted tone-pair->digit map:
  (3,1)0 (2,0)1 (0,3)2 (1,0)3 (0,2)4 (2,2)5 (2,3)6 (1,1)7 (0,0)8 (2,1)9 (3,2)A (0,1)B (1,3)C (3,3)D (1,2)E (3,0)F
- Durations alternate 615/492 (=600/480 x1.025). 8 data packets: 97 sym (seg7=58).
- Frame: sync "DABCA1"(6) + length(3 hex digits = packet bytes) + FEC digits. skip=9.
- FEC: digits->4 bits MSB; COLUMN de-interleave depth=ncw(=len(bits)//7); Hamming(7,4) each -> 4 bits.
  Gives 25-byte packets (seg7=14). ALL 8 validate NR magic + CRC32.
- packet = NR|idx|total|stream_crc:u32be|len|data|crc32. total=6, idx 0-5 (2 dup retransmits).
  Dedup by picking the combo whose concat matches stream_crc 85c42dda -> zlib inflate.
- **DISPATCH = DISPATCH-6BF8878E29E77858F898C3F0A5BF922B5544684FA871AB5C**

## STAGE 3 — nARC chain (in progress)
- nARC -> 17 records [u32le len|ciphertext]. Each: XOR SHAKE256('QB'||u32be(seq)||previous) -> zlib.
- previous[1]=dispatch; previous[n]=canonical answers of records 1..n-1 joined by LF.
- Each of 17 LAYERS (ciphertexts) inflates to NRC4 + REPEATED [u32le len|JSON] = MULTIPLE records.
- previous(layer N) = ALL canonical answers so far (every record, printed order) joined by LF.
- Keystream = SHAKE256(b'QB'||u32be(layer_seq)||previous). layer1 prev=DISPATCH.
- layer17 (46B) = terminal = UTF-8 flag (print raw, don't parse).
- SOLVED answers: L1r1 Unglossed Register; L1r2 Serpentine Film=JDAKO42MIRMQDI2WCPLE4AOYYAJJHYUR.
- L2: Binary Lattice, Reordered Alphabet (in progress). Driver: drv2.py + answers_flat.json.


## STAGE 3 chain — CONFIRMED MODEL + progress
- previous(layer N) = PREVIOUS LAYER's answers ONLY (not cumulative), joined by LF.
- Each layer = NRC4 + repeated [u32le len|JSON]; 2 records per layer so far.
- Driver: chain_drv.py reads answers_layers.json (list of per-layer answer lists).
- SOLVED (answers_layers.json): L1 Unglossed Register, Serpentine Film; L2 Binary Lattice,
  Reordered Alphabet; L3 Lane Permutation, Latent Channel. All validated by next-layer decrypt.
- L4 (in progress): Projection Calc (6x6 grid from noisy projections+totals, 7 faults),
  Archive of Echoes: Broken Directory (2-revision block chain, XOR-whiten+RLE+XOR-delta+CRC chain).
