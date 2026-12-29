# Cold Storage
category: Forensics
board: Forensics
points: 300
author:
file: cold-storage.zip
flag: RAITCTF{fr33l1st_wh1sp3rs_thumbn41ls_n3v3r_f0rg3t_j0urn4l_k3pt_th3_k3y_2e8490}

## Description
The handout is a decrypted ext4 userdata partition from an Android 14 phone whose owner deleted a chat and pressed the panic button in a photo vault app, with the task of recovering the three pieces she was paid for.

## Solution
### Overview
Three pieces survive in three different places: deleted SQLite free space, an orphaned thumbnail, and the ext4 journal. The vault's preferences hold a full flag that is a decoy. The real work is rebuilding the vault key from an old config kept in the journal, because the panic button only overwrote the current config.

### 1. Two apps matter
`debugfs -R "rdump / dump"` extracts the live files. The chat app `io.nightjar.chat` holds `nightjar.db`, and the photo vault `com.coldstore.vault` holds `vault.cfg`, `box/0001.cvb` and an encrypted thumbnail cache.

### 2. Piece one: deleted chat
The chat app sets `PRAGMA secure_delete=OFF`, so deleted rows stay in the file. The week 50 manifest is zlib compressed and spills onto a freed overflow page. Joining the two parts decompresses with a valid checksum and gives piece one `fr33l1st_wh1sp3rs`, plus the box code rule: the slip seal exactly as printed, then `kestrel` straight after. The week 49 piece `c0ld_tr41l_g0n3` is marked void.

### 3. The journal kept the config
The vault derives three keys. `vault.cfg` uses AES-256-GCM with a key from a label hashed together with the signing cert. Thumbnails use AES-128-CTR keyed from the vault id. The box uses AES-256-GCM with PBKDF2 over the code and `android_id`, salted with the cert hash and a `kdf_salt`. The panic button overwrites `vault.cfg` and drops `kdf_salt`, so the box cannot open without it. The config is small enough to live inline in the 512-byte inode, so every journalled inode kept an old copy. Scanning each inode slot recovers all three generations.

![The solver prints the three recovered config generations and carves the slip thumbnail. | Generation 2 keeps the salt the panic wipe dropped, plus the seal and piece two.](../assets/Foren - Cold Storage/01-breakthrough.png)

### 4. Piece two: the shredded slip
The slip photo was zeroed, but its thumbnail was only deleted. With the vault id we compute the encrypted JPEG header and search each block. The match decrypts to a full JPEG whose seal is `CS-XPTV-NW6F` and whose text gives piece two `thumbn41ls_n3v3r_f0rg3t`.

### 5. Piece three: the box as it is now
The code is the seal followed by `kestrel`, the `android_id` comes from `settings_ssaid.xml`, and the salt is generation 2. The current box decrypts and passes GCM, which confirms the seal, and its note gives piece three.

![The full solver run reads all three pieces and assembles the final flag. | The current box decrypts and passes GCM, proving the seal and salt were read correctly.](../assets/Foren - Cold Storage/02-flag.png)

### Traps
- The vault preferences hold `RAITCTF{pr3fs_4r3_n0t_pr00f_882a49}`, a complete decoy flag.
- An older box in the journal opens with the week 49 code and generation 1 salt, giving `b0x_r3m3mb3rs_3v3ryth1ng_1f9627`. The instructions ask for the box as it is now, so this is a decoy.
