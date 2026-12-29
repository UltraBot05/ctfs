# Shattered
category: Miscellaneous
board: Misc
points: 300
author:
file: Shattered.zip
flag: RAITCTF{shattr-7XnxMJcmzi5CgoxJta8IWZE4ulIMg7OvtrmBS1zansGnIkFyyY7yzbzDr}

## Description
A single archive, Shattered.zip, containing archive.pdf and player.md. The PDF holds a custody record that was sealed, redacted, and sealed again, and the task is to recover its full release phrase. There is no website or remote service.

## Solution
### Overview
The flag comes in three parts, and each stage hands the key to the next. The PDF was redacted by appending a new revision rather than replacing the old bytes, so the original draft and its faulty signature are still inside. The first signature is a single-branch RSA-CRT fault that leaks a factor of the modulus, which gives the private key. That key opens an RSA escrow for part two and authenticates an embedded ledger. The ledger defines a time-lock puzzle whose answer unmasks part three. The parts and how we reach each one are below.

| Part | Source | Key used |
|---|---|---|
| 1 | Original PDF revision 1 content stream | none, read directly |
| 2 | RSA escrow in the final signature dict | private key from the faulty signature |
| 3 | Time-lock tail in the embedded ledger | ledger N and g, full squaring run |

### 1. Recover part one from the old revision
The PDF has two `%%EOF` markers and two cross-reference sections, so the draft is still present. Decompressing the original content stream (object 4 0) shows a DRAFT revision 1 note with the first segment, `RAITCTF{shattr-7XnxMJcmz`. Rendering only the latest page would miss it.

### 2. Factor the modulus from the faulty signature
Both revisions carry a signature dict over SHA-256 of the `/ByteRange` data with the same N and e. The first signature does not verify. Instead of ignoring it, we test for an RSA-CRT fault: a signature correct modulo one prime and wrong modulo the other reveals a factor.

```python
H = int.from_bytes(hashlib.sha256(signed_bytes).digest(), 'big')
p = math.gcd((pow(signature, e, N) - H) % N, N)
q = N // p
```

This yields two 1024-bit primes, and `d = pow(e, -1, (p-1)*(q-1))`.

### 3. Open the RSA escrow for part two
The final signature dict adds an `/Escrow` field: RSA encryption of 32 bytes of archive key followed by a short note. Decrypting with the recovered key gives the key and the note `i5CgoxJta8IWZE4ulIMg7Ovt`, which is part two.

### 4. Authenticate and decrypt the ledger
The embedded attachment `ledger.sealed` has the layout `MSL1 || nonce || ciphertext || tag`, with `keystream = SHAKE-256(archive_key || nonce)` and `tag = HMAC-SHA256(archive_key, nonce || ciphertext)[:16]`. We verify the HMAC before trusting any bytes, then XOR to recover a JSON ledger. It specifies t = 2^33, a modulus N, a base g, and a masked tail.

### 5. Run the time-lock
`y = g^(2^t) mod N` is 8,589,934,592 successive modular squarings, each depending on the last, so it cannot be split across threads. We used a C++ helper with GMP that checkpoints every 20 million steps so the run can stop and resume.

```python
x = g % N
for _ in range(t):
    x = (x * x) % N
y = x
```

![The GMP time-lock solver grinding through billions of modular squarings. | Shows the sequential squaring run that cannot be parallelized, partway to the target.](../assets/Shattered/00_timelock_progress.png)

Part three is `masked_tail XOR SHAKE-256(y)`, which decodes to `rmBS1zansGnIkFyyY7yzbzDr}`. Concatenating the three parts gives the flag.

![The solver reaching the final checkpoint and printing the complete recovered flag. | Confirms the full squaring run finished and the masked tail decrypted correctly.](../assets/Shattered/01_flag_recovered.png)

### Traps
- The ledger N and g are not the PDF signature's RSA modulus, so the recovered private key does not shortcut the time-lock.
- The tag must be checked before decryption; trusting the ciphertext first risks acting on forged bytes.
