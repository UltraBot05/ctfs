# Lighthouse Keeper
category: Forensics
board: Forensics
points:
author:
file: lighthouse.zip
flag: RAITCTF{r0ll_f0rw4rd_p4st_th3_t0rn_ch3ckp01nt_6502e8}

## Description
The handout is a 4 GiB raw disk image (`lighthouse.img.zst`) from a seized Linux box, with SHA256SUMS, asking what the last deal was and why nobody wants it on record.

## Solution
### Overview
The crew kept its payment ledger on a home-made encrypted filesystem called SHFS, which is log-structured. Its mount tool reads only the last checkpoint, and its roll-forward option is unimplemented. The last deal was logged after that checkpoint, then deleted, and the crash hit before the delete was checkpointed. Replaying the log by hand recovers the synced ledger, and the deleted row is still in a SQLite freeblock plus an overflow page.

### 1. Disk layout and notes
The GPT disk has an EFI partition, a btrfs root labelled `lantern`, and a third partition with magic `SHFS`. With no btrfs tools available, a brute-force parser dumps every leaf, including stale copy-on-write versions, which exposes the negotiator's notes and four versions of `shfs.conf`.

### 2. Build the password
The notes say the password is three parts joined with dots:

| Part | Source | Value |
|---|---|---|
| harbour word | xattr `user.pin` on the lighthouse photo | kittiwake |
| bad sector | slack bytes of the one block whose crc32c fails | u0yE72b4Vs9Z |
| nanos | otime of subvolume 259 | 676597305 |

The password is `kittiwake.u0yE72b4Vs9Z.676597305`. Each rekey left a different salt, and the conf must match the header wrap epoch. The SHFS header stores that epoch, and the conf written at exactly that time has salt `b6c064ea1033c42a6dd14532132d3222`, the only salt that unlocks the key.

### 3. Unlock and roll forward
The 32-byte master key is sealed with XChaCha20-Poly1305, with the key derived by scrypt over the password and salt. Each segment is authenticated with a key derived from the master key and segment id. The last valid checkpoint is generation 41 at segment id 54. Session 14, which created `st_brigid.txt` and synced the ledger, sits in segments 55 to 57 after that checkpoint, and segment 58 is a half-written checkpoint from the crash. Replaying the log applies those writes on top of checkpoint 41, the roll-forward the tool never implemented.

![The master key unlocks with the epoch-matched salt and the log replays session 14. | Segments 55 to 57 sit after checkpoint 41, so no checkpoint contains these writes.](../assets/Forensice - Lighthouse Keeper/01-breakthrough.png)

### 4. Carve the deleted row
The rolled-forward `ledger.db` has live payment ids 1 to 56, with 42 and 55 missing. The delete left the cell as a freeblock, which only overwrites its first four bytes, so the record header survives. Rebuilding the payload size, computing SQLite's local and overflow split, and following the pointer to page 24 recovers the deleted row. Its memo is split between the freed cell and that overflow page, and holds the flag.

![carve.py reads the deleted payments row and follows its overflow chain to page 24. | The deleted St Brigid payment row carries the flag across the freed cell and that page.](../assets/Forensice - Lighthouse Keeper/02-flag.png)

### Traps
- The same database holds two `FLAG{...}` strings, one in a live row and one that is probably deleted row 42. Neither uses the `RAITCTF{...}` format, and both are decoys.
- Only the salt matching the header wrap epoch unlocks the key. The other three conf versions fail.
