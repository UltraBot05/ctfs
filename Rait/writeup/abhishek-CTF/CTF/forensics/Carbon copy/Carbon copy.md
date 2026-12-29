# Carbon Copy — Forensics / Data Analysis Writeup
  
**Challenge:** Carbon Copy  
**Category:** Forensics / Data Analysis  
**Archive:** `CTF/carbon-copy.zip`
  
## Flag
  
```text
RAITCTF{p1858_r6_e365e2a98440}
```
  
---
  
## Overview
  
The archive contains two CSV datasets from a printing/recall system:
  
- `manifest.csv` — the expected copies for each ticket/revision, including `kind`, `stamp`, and the recall/print window `[start_ms, end_ms]`.
- `sensors.csv` — physical sensor events (`FEED`, `EXIT`, `VOID`) with UTC millisecond timestamps and press IDs.
  
The goal is to find the one valid **final** copy that:
  
1. belongs to the press affected by the recall: **press-12**,
2. has `EXIT` strictly between `start_ms` and `end_ms`,
3. has no `VOID` for the same `(ticket, revision)`.
  
---
  
## 1. Inspect the archive
  
```bash
unzip -l /mnt/d/Abhii/hermes/CTF/carbon-copy.zip
mkdir -p /tmp/carbon-copy
unzip -o /mnt/d/Abhii/hermes/CTF/carbon-copy.zip -d /tmp/carbon-copy
cd "/tmp/carbon-copy/Carbon Copy"
ls -lh
```
  
Files:
  
```text
Carbon Copy/README.md
Carbon Copy/manifest.csv   ~1.3 MB
Carbon Copy/sensors.csv    ~1.8 MB
```
  
`README.md`:
  
```text
# Carbon Copy
  
A recall affected press-12. Identify the one valid final copy that exited strictly inside its recall window. Submit RAITCTF{ticket_rN_stamp}, using the lowercase ticket including its p, decimal revision N and the exact stamp.
  
Join manifest.csv and sensors.csv by ticket AND revision. The EXIT time must be greater than start_ms and less than end_ms. A VOID for that same ticket and revision cancels the print, even if it arrives later. Times are UTC milliseconds. Each ticket and revision belongs to one press.
```
  
---
  
## 2. Understand the data
  
First rows:
  
```bash
head -5 sensors.csv
head -5 manifest.csv
wc -l sensors.csv manifest.csv
```
  
`manifest.csv` columns:
  
```text
ticket,revision,kind,stamp,start_ms,end_ms
```
  
`sensors.csv` columns:
  
```text
ticket,revision,press,event,utc_ms
```
  
Dataset facts:
  
- `manifest.csv`: **24,000** rows, one per `(ticket, revision)` pair.
- `sensors.csv`: **49,578** rows.
- `manifest` kinds: `final` (12,036) and `proof` (11,964).
- Sensor events: `EXIT` (24,000), `FEED` (24,000), `VOID` (1,578).
- Every `(ticket, revision)` pair appears in both files and belongs to exactly one press.
- Most pairs have one `FEED`, one `EXIT`, and either zero or one `VOID`.
- `press-12` has **890** unique pairs and **1,998** sensor rows, including **218** `VOID` events.
  
---
  
## 3. Solve with Python
  
Save this as `solve.py` in the extracted `Carbon Copy` directory:
  
```python
import csv, collections
  
manifest = list(csv.DictReader(open('manifest.csv')))
sensors = list(csv.DictReader(open('sensors.csv')))
  
# Join sensors to manifest by BOTH ticket and revision.
by_pair = collections.defaultdict(list)
for row in sensors:
    by_pair[(row['ticket'], row['revision'])].append(row)
  
matches = []
  
for m in manifest:
    key = (m['ticket'], m['revision'])
    rows = by_pair[key]
  
    # Every row for this pair has the same press, but collect the set to be safe.
    presses = {r['press'] for r in rows}
  
    exits = [int(r['utc_ms']) for r in rows if r['event'] == 'EXIT']
    voids = [r for r in rows if r['event'] == 'VOID']
  
    start = int(m['start_ms'])
    end = int(m['end_ms'])
  
    in_window = any(start < t < end for t in exits)
  
    # Rules from README:
    #   - press-12 was affected by the recall
    #   - kind must be final
    #   - EXIT must be strictly inside (start_ms, end_ms)
    #   - any VOID for the same ticket/revision cancels the print
    if (m['kind'] == 'final'
            and 'press-12' in presses
            and in_window
            and not voids):
        matches.append((m, rows))
  
print('Matches:', len(matches))
  
for m, rows in matches:
    print('---')
    print(m)
    for r in rows:
        print(' ', r)
  
    flag = f"RAITCTF{{{m['ticket'].lower()}_r{m['revision']}_{m['stamp']}}}"
    print('Flag:', flag)
```
  
Run it:
  
```bash
python3 solve.py
```
  
Output:
  
```text
Matches: 1
---
{'ticket': 'P1858', 'revision': '6', 'kind': 'final', 'stamp': 'e365e2a98440', 'start_ms': '1800000219154', 'end_ms': '1800000221154'}
  {'ticket': 'P1858', 'revision': '6', 'press': 'press-12', 'event': 'FEED', 'utc_ms': '1800000217654'}
  {'ticket': 'P1858', 'revision': '6', 'press': 'press-12', 'event': 'EXIT', 'utc_ms': '1800000219885'}
Flag: RAITCTF{p1858_r6_e365e2a98440}
```
  
---
  
## 4. Verify the matching record
  
Only one record satisfies every condition:
  
| Field | Value |
|---|---|
| Ticket | `P1858` |
| Revision | `6` |
| Kind | `final` |
| Stamp | `e365e2a98440` |
| Start (ms) | `1800000219154` |
| End (ms) | `1800000221154` |
| EXIT (ms) | `1800000219885` |
| EXIT inside window? | Yes: `1800000219154 < 1800000219885 < 1800000221154` |
| Press | `press-12` |
| VOID | None |
  
The `FEED` event at `1800000217654` is also present, which is the normal sequence (`FEED` then `EXIT`). There is no `VOID` for `(P1858, 6)`.
  
---
  
## 5. Format the flag
  
The README specifies:
  
```text
RAITCTF{ticket_rN_stamp}
```
  
- lowercase ticket, including its `p`: `p1858`
- literal `r` + decimal revision `N`: `r6`
- exact stamp: `e365e2a98440`
  
Final flag:
  
```text
RAITCTF{p1858_r6_e365e2a98440}
```
  
---
  
## Common mistakes
  
| Mistake | Effect |
|---|---|
| Joining on `ticket` only, ignoring `revision` | Each ticket has multiple revisions; sensor rows get mixed |
| Using `<=`/`>=` for the window | README requires **strictly** `start_ms < EXIT < end_ms` |
| Ignoring `VOID` rows | A VOID cancels that ticket/revision, even if it arrives later |
| Filtering to only `final` rows but forgetting `press-12` | More than one record can pass the remaining checks |
| Uppercasing the ticket in the flag | README asks for lowercase ticket including `p` |
| Keeping the leading zeros or wrong revision format | Revision is decimal, no leading zeros — here `r6` |
  
## Files created during the solve
  
| Path | Purpose |
|---|---|
| `/tmp/carbon-copy/Carbon Copy/` | Extracted challenge data |
| `/tmp/carbon-copy/Carbon Copy/solve.py` | Reproduction script |