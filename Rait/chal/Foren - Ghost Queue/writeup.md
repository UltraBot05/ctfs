# Ghost Queue — RAITCTF 2026 Writeup

**Category:** Forensics / Memory Analysis  
**Challenge archive:** `ghost-queue.zip`  
**Flag:** `RAITCTF{cedar_9383fa4e54}`  
**Verification:** Recovered from the supplied memory snapshot and matched to the receipt ledger. **Accepted by RAITCTF (confirmed by the challenge participant after submitting the flag).**

## Challenge

The README says that at **epoch 405**, **line-17** stalled with one ticket at the head of its queue. We need to identify that ticket's destination, look up its receipt, and submit `RAITCTF{destination_receipt}` in lowercase.

The archive provides:

- `workers.csv`: tells us which worker (and CR3 register) corresponds to an epoch and lane.
- `capture.raw`: a synthetic x86-64 physical memory snapshot, containing page tables and worker memory.
- `receipts.csv`: a large table indexed by **both ticket and worker**.
- `readva.py`: an optional Volatility 3 helper for reading virtual memory.
- `README.md`: the challenge instructions.

## 1. Find the correct worker

The important clue is `epoch=405` and `lane=line-17`. Looking up that exact pair in `workers.csv` yields:

```csv
epoch,lane,worker,cr3
405,line-17,6268abf3,0x26c000
```

So our worker is **`6268abf3`**, and its CR3 is **`0x26c000`**. The CR3 tells the memory reader where that worker's top-level page table begins. Reading physical memory directly at virtual address `0x401080` would be wrong: we need to walk the virtual-address page tables first.

## 2. Follow the memory pointer

The README states that virtual address `0x401080` stores an eight-byte *little-endian pointer* to the front queue record.

With CR3 `0x26c000`, translating `0x401080` through the four-level x86-64 page tables leads to **physical address `0x11d080`**. The eight bytes there are:

```text
80 0f 60 00 00 00 00 00
```

Because the value is little-endian, this is the pointer **`0x600f80`**, not the bytes read left to right as a conventional number.

Translating virtual address `0x600f80` leads to **physical address `0x7d5f80`**. Reading the 32-byte queue record, trimming the trailing NUL (`00`) padding, and decoding ASCII gives:

```text
88c928d2189e cedar
```

This gives us:

- **Ticket:** `88c928d2189e`
- **Destination:** `cedar`

![Screenshot 1 — Genuine execution evidence, showing the memory pointer and the decoded queue record](screenshots/01_memory_pointer_and_ticket.png)

*Screenshot 1: An actual terminal capture of the solver's memory-decoding output.*

## 3. Join against the receipt ledger

The README explicitly warns that receipts must be matched by **ticket and worker together**. We use both values, `88c928d2189e` and `6268abf3`, in `receipts.csv`.

The unique matching CSV row is:

```csv
ticket,worker,receipt
88c928d2189e,6268abf3,9383fa4e54
```

Therefore the receipt is **`9383fa4e54`**.

Constructing the requested lowercase flag gives:

```text
RAITCTF{cedar_9383fa4e54}
```

![Screenshot 2 — Genuine execution evidence, showing the receipt match and derived flag](screenshots/02_receipt_match_and_flag.png)

*Screenshot 2: An actual terminal capture of the ledger match and derived flag. The flag was subsequently accepted by RAITCTF, as confirmed by the participant; this screenshot captures local verification, not the website confirmation.*

## 4. Reproduce the full solve

The following complete script reads the **original ZIP directly**, looks up the worker and receipt, translates the virtual memory addresses by walking x86-64 page tables, and prints the flag. It requires **Python 3 only** — no Volatility or external Python packages.

Save the code as `solve.py` next to the challenge ZIP, then run:

```bash
python solve.py ghost-queue.zip
```

On Windows PowerShell, `py solve.py ghost-queue.zip` also works if Python is installed.

### Complete solver code

```python
#!/usr/bin/env python3
"""Recover the Ghost Queue flag directly from the challenge ZIP.

Usage: python solve.py ghost-queue.zip
Requires only Python 3 standard-library modules; no Volatility installation.
"""
import csv
import io
import re
import struct
import sys
import zipfile

EPOCH = '405'
LANE = 'line-17'
POINTER_ADDRESS = 0x401080
RECORD_SIZE = 32


def zip_member(z, suffix):
    matches = [name for name in z.namelist() if name.endswith('/' + suffix) or name == suffix]
    if len(matches) != 1:
        raise ValueError(f'Expected exactly one {suffix}, found {len(matches)}')
    return z.read(matches[0])


def rows(text):
    return list(csv.DictReader(io.StringIO(text.decode('utf-8-sig'))))


def read_physical(image, offset, size):
    if offset < 0 or offset + size > len(image):
        raise ValueError(f'Physical address out of bounds: {offset:#x}')
    return image[offset:offset + size]


def virtual_to_physical(image, cr3, va):
    """Walk four-level x86-64 page tables in a synthetic 4 KiB-page dump."""
    table = cr3 & ~0xFFF
    for level, shift in [('PML4', 39), ('PDPT', 30), ('PD', 21), ('PT', 12)]:
        index = (va >> shift) & 0x1FF
        entry_offset = table + 8 * index
        entry = struct.unpack('<Q', read_physical(image, entry_offset, 8))[0]
        if not entry & 1:
            raise ValueError(f'Unmapped virtual address {va:#x}: {level} entry {entry:#x}')
        if shift in (30, 21) and (entry & (1 << 7)):
            raise ValueError('Unexpected large page; challenge uses 4 KiB pages')
        table = entry & 0x000FFFFFFFFFF000
    return table + (va & 0xFFF)


def read_virtual(image, cr3, va, size):
    result = bytearray()
    while len(result) < size:
        pa = virtual_to_physical(image, cr3, va)
        chunk = min(size - len(result), 0x1000 - (va & 0xFFF))
        result.extend(read_physical(image, pa, chunk))
        va += chunk
    return bytes(result)


def solve(path):
    with zipfile.ZipFile(path) as z:
        workers = rows(zip_member(z, 'workers.csv'))
        receipts = rows(zip_member(z, 'receipts.csv'))
        image = zip_member(z, 'capture.raw')

    selected = [row for row in workers if row['epoch'] == EPOCH and row['lane'] == LANE]
    if len(selected) != 1:
        raise ValueError(f'Expected one worker for {EPOCH}/{LANE}; found {len(selected)}')
    worker = selected[0]['worker']
    cr3 = int(selected[0]['cr3'], 0)

    print('=== SCREENSHOT 1: worker and queue record ===')
    print(f'epoch={EPOCH}  lane={LANE}')
    print(f'worker={worker}  CR3={cr3:#x}')
    print(f'pointer variable VA={POINTER_ADDRESS:#x}')
    pointer_pa = virtual_to_physical(image, cr3, POINTER_ADDRESS)
    pointer_bytes = read_virtual(image, cr3, POINTER_ADDRESS, 8)
    head = struct.unpack('<Q', pointer_bytes)[0]
    print(f'pointer variable PA={pointer_pa:#x}')
    print(f'pointer bytes (little-endian)={pointer_bytes.hex(" ")}')
    print(f'front record VA={head:#x}')
    record_pa = virtual_to_physical(image, cr3, head)
    data = read_virtual(image, cr3, head, RECORD_SIZE)
    print(f'front record PA={record_pa:#x}')
    print(f'raw 32 bytes={data.hex(" ")}')
    ticket, destination = data.rstrip(b'\0').decode('ascii').split()
    print(f'ticket={ticket}')
    print(f'destination={destination}')

    matches = [row for row in receipts if row['ticket'] == ticket and row['worker'] == worker]
    if len(matches) != 1:
        raise ValueError(f'Expected one matching receipt; found {len(matches)}')
    receipt = matches[0]['receipt']
    flag = f'RAITCTF{{{destination.lower()}_{receipt.lower()}}}'
    assert re.fullmatch(r'RAITCTF\{[a-z]+_[a-f0-9]+\}', flag)

    print('\n=== SCREENSHOT 2: receipt join and recovered flag ===')
    print('join keys: ticket + worker')
    print(f'ledger record: {ticket},{worker},{receipt}')
    print(f'destination={destination.lower()}')
    print(f'receipt={receipt.lower()}')
    print(f'FLAG: {flag}')
    print('Status: recovered and verified against the supplied files.')
    print('Platform acceptance must be checked by submitting the flag.')
    return flag


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python solve.py ghost-queue.zip')
    solve(sys.argv[1])
```

### Verified command output

```text
=== SCREENSHOT 1: worker and queue record ===
epoch=405  lane=line-17
worker=6268abf3  CR3=0x26c000
pointer variable VA=0x401080
pointer variable PA=0x11d080
pointer bytes (little-endian)=80 0f 60 00 00 00 00 00
front record VA=0x600f80
front record PA=0x7d5f80
raw 32 bytes=38 38 63 39 32 38 64 32 31 38 39 65 20 63 65 64 61 72 00 00 00 00 00 00 00 00 00 00 00 00 00 00
ticket=88c928d2189e
destination=cedar

=== SCREENSHOT 2: receipt join and recovered flag ===
join keys: ticket + worker
ledger record: 88c928d2189e,6268abf3,9383fa4e54
destination=cedar
receipt=9383fa4e54
FLAG: RAITCTF{cedar_9383fa4e54}
Status: recovered and verified against the supplied files.
Platform acceptance must be checked by submitting the flag.
```

## 5. Alternative: use the supplied Volatility 3 reader

The challenge also provides `readva.py`. If you prefer following the original recommended route, extract the ZIP, install Volatility 3 into your Python environment, and use these commands from the extracted `Ghost Queue` directory:

```bash
python -m pip install volatility3
python readva.py 0x26c000 0x401080 8
python readva.py 0x26c000 0x600f80 32
```

The first command reads the pointer; the second reads the NUL-padded record. Then locate the ticket/worker pair in the receipt ledger using a CSV lookup (or the full solver above).

## Evidence and screenshots

This package includes exactly two execution screenshots:

1. `screenshots/01_memory_pointer_and_ticket.png` — shows the selected worker, CR3, address translations, ticket and destination.
2. `screenshots/02_receipt_match_and_flag.png` — shows the receipt ledger match and final derived flag.

Both screenshots were captured from **real execution against the uploaded challenge archive**, not produced as fictional platform evidence. **Submission result: Accepted**, as confirmed by the challenge participant. Neither screenshot shows the website's acceptance message; if a competition requires visual proof of acceptance, use a genuine screenshot of that message in place of the second image.

## Final flag — accepted

```text
RAITCTF{cedar_9383fa4e54}
```

**Submission status:** Accepted on RAITCTF (participant-confirmed). The terminal evidence above was captured before submission; it remains valid as reproducible solution evidence.
