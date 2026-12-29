# PALIMPSEST
category: Cryptography
points: 150
author: devjr
file: palimpsest.zip
flag: BYPASS_CTF{the_quill_remembers_which_way_it_last_turned}
full: writeup/palimpsest_writeup.txt

## Description
An old field cipher machine turned up in an archive, together with a stack of its traffic. The wiring diagram survived in full — but the page of the manual that described how the wheels advance between keypresses is gone. Reconstruct the missing mechanism from the surviving traffic, decrypt the final message, and recover the key.

Everything you need is in the attached files: the complete public machine, the calibration traces, the sample messages, the target, and the encrypted flag.

Flag format: BYPASS_CTF{...}

## Solution
### Overview
The zip holds a 10-wheel rotor machine. `machine.json` documents the wiring, the per-letter encryption, a tree linking the wheels (0 is the root, 1 and 2 its children, and so on down to 7, 8, 9) and an "engage set" of window positions per wheel. The stepping rule is missing. We rebuilt it from `short_records.json` (14 traces with windows after every keypress) and `samples.json` (7 messages with windows only at word ends), then decrypted `final.json`. The plaintext and final windows form the AES-256-GCM key for `flag.enc`, so the GCM tag confirms an exact answer.

### 1. Order and shape of a press
Encrypting the first letter of a record with the start windows matches the ciphertext, so the machine encrypts first and steps afterwards. Between presses, wheels only move by +1 or -1, and the wheels that move are always connected in the tree. A press is a pulse that starts at one wheel and walks along the links. Record R9 shows it: wheel 5 lands on an engage position and passes the pulse up to 2, which also engages and passes up to 0. Wheel 0 does not engage, so the pulse goes down to 1, then 3, then 7, which has no children.

### 2. Hidden direction and flip rule
The first press of every record moves only by +1, so each wheel stores a direction that starts at +1 and can flip. A wheel going + sends the pulse to its left child, a wheel going - to its right child (wheel 4 has only wheel 9). Our test script `discover.py` tried four flip rules against all 21 messages:

| Flip rule | Messages explained |
|---|---|
| never flip | 12 |
| always flip | 12 |
| sender window < my window | 11 |
| sender window > my window | 21 |

### 3. Start wheel
With the flip rule fixed, we tried all 10 start wheels on every press of the samples and kept the paths that matched the ciphertext and word-end windows. That left 329 presses with exactly one possible start wheel. Formulas using only windows failed. The clue was that 7 of the 10 single-press records type P or Q, so the letter matters. Counting `(start - letter - window[k]) mod 10` per wheel gave a spike at 0 for every `k`. The wheel `k` that works is wheel 7 on the first press and afterwards the last wheel that moved on the previous press, which held in 323 of 323 checkable presses.

### The stepping rule
Per message, reset every direction to +1 and set `last = 7`. For each keypress:

1. Encrypt the letter with the current windows.
2. Start at wheel `(plaintext letter + window[last]) mod 10`.
3. Move the wheel one step in its direction.
4. If the sender's window is now strictly higher than this wheel's, flip this wheel's direction.
5. On an engage position go to the parent, otherwise go to the left child (+) or right child (-).
6. Stop if there is no next wheel or it already moved this press, and set `last` to this wheel.

This reproduces all 14 short records and all 7 samples.

### 4. Decrypt and open the flag
Decryption uses the same stepping, driven by the plaintext letter just recovered. The final plaintext is `WBRBCZARZGIIEJVULRSXDDFPSNKEJYGXLKRGODGNBVJFIZPH` with end windows `10,14,17,14,6,25,9,15,4,17`. The key is:

```python
key = hashlib.sha256(f"PALIMPSEST-v1|{plain}|{windows}".encode()).digest()
```

AES-256-GCM decryption of `flag.enc` passes the tag. The full `solve.py` (standard library only, with a small AES built in) and `discover.py` are in `writeup/palimpsest_writeup.txt`. Run `python3 solve.py palimpsest.zip`.

### Traps
- The README says stepping is "fully determined by the state of the machine". We read that as windows only and lost most of our time there. The typed letter and the last-moved wheel are part of the state.
- Use the plaintext letter for the start wheel even when decrypting.
- Compare windows after both wheels have moved. Equal windows do not flip, and the child is chosen with the direction after the flip.
- The final message is random letters, so a nearly right mechanism looks no different from a wrong one. Only the GCM tag tells you.
