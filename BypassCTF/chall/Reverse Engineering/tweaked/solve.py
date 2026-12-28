#!/usr/bin/env python3
"""Recover the real accepted flag from the supplied 'tweaked' ELF."""
from pathlib import Path

binary = Path("tweaked").read_bytes()

# In this ELF, .rodata's virtual address and file offset are both 0x2000.
# So these addresses from `readelf -sW tweaked` also work as file offsets.
def grab(address, size):
    data = binary[address:address + size]
    assert len(data) == size, "Wrong binary or offsets"
    return data

MASK = 0x3C  # Used by boot() when ptrace(PTRACE_TRACEME) succeeds.

# boot() handles the first item differently: it uses a preloaded register,
# then reads the encoded bytes starting at index 1.
def boot_decode(address, size, first_register_value):
    encrypted = grab(address, size)
    return bytes([first_register_value ^ MASK] +
                 [byte ^ MASK for byte in encrypted[1:]])

sbox = boot_decode(0x21E0, 256, 0x5F)
k1   = boot_decode(0x21A0,  50, 0xB8)
k2   = boot_decode(0x2160,  50, 0xF0)
rot  = boot_decode(0x2120,  50, 0x38)
tgt  = boot_decode(0x20E0,  50, 0xFB)

assert len(set(sbox)) == 256, "S-box must be invertible"
inverse_sbox = {value: index for index, value in enumerate(sbox)}

def ror8(value, amount):
    amount &= 7
    return ((value >> amount) | (value << (8 - amount))) & 0xFF

def rol8(value, amount):
    amount &= 7
    return ((value << amount) | (value >> (8 - amount))) & 0xFF

key = bytearray()
for i in range(50):
    # Forward: rol8((SBOX[input[i]] + K1[i]) & 255, R[i]) ^ K2[i] == TGT[i]
    rotated = tgt[i] ^ k2[i]
    sbox_value = (ror8(rotated, rot[i]) - k1[i]) & 0xFF
    key.append(inverse_sbox[sbox_value])

# Independently check every byte with the original forward formula.
assert all(
    (rol8((sbox[byte] + k1[i]) & 0xFF, rot[i]) ^ k2[i]) == tgt[i]
    for i, byte in enumerate(key)
)

# This is a deliberately misleading, 44-byte alternative check.
decoy = bytes(a ^ b for a, b in zip(grab(0x20A0, 44), grab(0x2060, 44)))
print("Decoy (not accepted):", decoy.decode())
print("Real flag:", key.decode())
