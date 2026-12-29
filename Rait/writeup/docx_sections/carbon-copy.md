# Carbon Copy
category: Forensics
board: Forensics
points:
author:
file: carbon-copy.zip
flag: RAITCTF{p1858_r6_e365e2a98440}

## Description
The handout is two CSV datasets from a printing and recall system, `manifest.csv` and `sensors.csv`, with a README asking us to identify the one valid final copy that exited strictly inside its recall window.

## Solution
### Overview
A recall affected press-12. We join the expected copies in `manifest.csv` with the physical sensor events in `sensors.csv` by both ticket and revision, then keep the single record that passes every rule from the README.

### 1. Read the rules
The README is precise. Join by ticket and revision together. The `EXIT` time must be strictly greater than `start_ms` and strictly less than `end_ms`. A `VOID` for the same ticket and revision cancels the print, even if it arrives later. Each ticket and revision belongs to one press, and the recall affected press-12.

### 2. Join and filter
`manifest.csv` has 24,000 rows, one per ticket and revision pair, split into `final` and `proof` kinds. `sensors.csv` has `FEED`, `EXIT` and `VOID` events with UTC millisecond timestamps. We group the sensor rows by (ticket, revision), then for each `final` manifest row on press-12 we check that some `EXIT` is strictly inside the window and that no `VOID` exists for that pair.

```python
in_window = any(start < t < end for t in exits)
if m['kind'] == 'final' and 'press-12' in presses \
        and in_window and not voids:
    matches.append(m)
```

### 3. The single match
Exactly one record passes. Ticket `P1858`, revision 6, kind `final`, stamp `e365e2a98440`. Its window is `1800000219154` to `1800000221154`, and its `EXIT` at `1800000219885` falls strictly inside. There is no `VOID` for the pair. The README format uses the lowercase ticket including its `p`, the literal `r` with the decimal revision, and the exact stamp.

![solve.py prints the single record passing every rule, with its final kind highlighted. | EXIT 1800000219885 falls strictly inside the recall window and no VOID cancels it.](../assets/Forensice - Carbon Copy/01-flag.jpg)

### Traps
- Joining on ticket alone mixes sensor rows from other revisions.
- Using `<=` or `>=` for the window is wrong. The README requires strict bounds.
- Filtering to `final` but forgetting press-12 leaves more than one record passing.
- The ticket is lowercase with its `p`, and the revision is decimal with no leading zeros.
