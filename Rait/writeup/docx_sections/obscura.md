# Obscura
category: Cryptography
board: Crypto
points: 200
author:
file: obscura.zip
flag: RAITCTF{obscura-OuC0HMF3cjWlR5WZtQvk1DjCyzcHl7IkFpnIJBvERMEzfEbFo8}

## Description
The handout is obscura.zip, holding a 500 MiB archive.bin recovered from the archived systems of Nexora Technologies, plus an evidence folder of corporate emails and a maintenance memo. No key and no cipher are named. The task is to regain access to the archive and find what the company hid.

## Solution
### Overview
archive.bin is a VeraCrypt volume with a hidden volume inside it. The whole challenge is finding two passwords, both of which are spelled out by the evidence rather than cracked. The outer password comes from the corporate memos, the hidden password from decoy files inside the outer volume, and the real flag lives in the hidden volume.

### 1. Identify the container
archive.bin is exactly 500 MiB, its first MiB measures 7.9998 bits per byte of entropy, and there is no header magic anywhere. A fixed round size, full entropy, and an encrypted header is the fingerprint of a VeraCrypt volume, so the game is the password.

### 2. Recover the outer password
The evidence names six companies, all emailing about the same migration. The memo gives the credential rule, that the format is the owner identity, the at-sign, and the migration year, and warns that no company is the owner just because its name appears in a maintenance report. Aether, Veyron, Obsidian, Helix, and Orion are only providers. The archive is Nexora's own system, record period 2018 to 2019, so the credential is Nexora@2019. Decrypting the 512-byte header with PBKDF2-HMAC-SHA512 at 500000 iterations and AES-256-XTS yields the magic VERA.

![Container fingerprint and both VeraCrypt headers decrypting to the VERA magic. | A headerless, round-sized, full-entropy blob is VeraCrypt, and the outer password checks out.](../assets/Cryp - Obscura/01-recon.png)

### 3. Rebuild the hidden password
The outer volume decrypts to a FAT32 filesystem with an empty backup tree. Its backup_report.txt says the confidential records were moved to secured storage, pointing at a hidden volume. The decoy files set the second password's rules.

| File | Clue |
|---|---|
| incident_notes.txt | project name in English, then its identifier, title case |
| recovery_log.txt | identifier 47, convention PROJECT_IDENTIFIER |
| access_policy.txt | underscore separator, numeric identifier, ends with ! |
| final_report.txt | project reference SILENT |

Assembled, the rules give Project_Silent_47!.

### 4. Open the hidden volume
A VeraCrypt hidden volume keeps its header in the second 64 KiB of the container, at byte offset 65536. Decrypting that header with Project_Silent_47! also returns VERA and points at a second FAT32 filesystem. Inside it is flag.txt.

![The solver accepts the outer then hidden passwords and decrypts the hidden volume. | Decrypting the second header with the rebuilt password proves the hidden volume exists.](../assets/Cryp - Obscura/02-solve.png)

![flag.txt recovered from the hidden volume. | This is the real per-challenge flag, not the loose decoy string.](../assets/Cryp - Obscura/03-flag.png)

### Traps
- RAITCTF{THE_SILENCE_WAS_THE_SECRET} is a decoy found loose in the outer decoy volume. The real flag is flag.txt inside the hidden volume.
- Any of the five provider companies looks like the owner. Only Nexora actually owns the archive, which is the whole point of the outer password.
