# Greyhaven The Last Evacuation
category: Forensics
points: 150
author: 4N5H-007
file: Greyhaven_The_Last_Evacuation.zip
flag: BYPASS_CTF{RUN-19B7067568_ACK-59B72360AA_AK-6D62D1450D_CL-0B39B69950}
full: writeup/teammate/Greyhaven_The_Last_Evacuation.txt

## Description
The quarantine zone of Greyhaven fell silent on September 17, 2034.

In the final hours before its collapse, an evacuation register was transmitted through the last operational relay. When the survivors returned, the original records were missing, and the recovered copies contradicted one another.

Thirteen collections of digital evidence remain scattered across abandoned systems. Reconstruct the events, distinguish authentic records from misleading artifacts, and uncover what really survived the evacuation.

Not everything that survived can be trusted.

Answer the four investigation questions provided in the README to reconstruct the flag.

Flag format: BYPASS_CTF{part1_part2_part3_part4}

## Solution
### Overview
The ZIP holds a README, `SHA256SUMS.txt` and 13 evidence folders (CSV, JSONL, EML, SQLite, PNG, PCAP, a FAT12 image and a nested ZIP). The README asks for four identifiers from the same closed case: the committed export run, the relay ACK for the final receipt, the archive key from the committed document, and the closure both reviewers accepted. Each collection links to the next through a shared identifier, and most collections contain decoys (failed runs, drafts, withdrawn closures). Our solver is the teammate script `writeup/teammate/Greyhaven_The_Last_Evacuation.txt` (a Python file). It needs Pillow and Python 3.11+ for `sqlite3.deserialize`, and works in memory on the ZIP.

### 1. Check integrity
Every file matches `SHA256SUMS.txt` except `README.md`, so the evidence files are intact.

### 2. Find the committed export run (collections 01 to 03)
From `dispatch_register.csv` we kept dispatches with gate WEST, class EVACUATION, state ISSUED, a seal ending in `7C2F` and issue time between 19:28:55 and 19:29:20 UTC. Several remain. A reader event in `reader_events.csv` has to match the dispatch and seal, be GRANTED with presence VERIFIED, and use an ACTIVE badge inside its validity window. Then we looked for an `EXPORT_COMMIT` in `workstation_events.jsonl` with the same session, workstation and dispatch. Local timestamps are corrected with `clock_calibration.csv`:

```python
utc = local_timestamp - timedelta(seconds=offset[workstation])
ok  = 0 <= (utc - login).total_seconds() <= 120
```

Dispatch `DS-224E33C1DD` leads to session `SS-F30D92BCCF` and a commit at 19:29:49 UTC. That candidate is `RUN-19B7067568`.

### 3. Follow the receipt to the ACK (collections 04 to 07)
For each `.eml` with `X-Relay-Run` set to a candidate run and `X-Relay-Status: ACCEPTED`, we took the bare `Message-ID` and joined `visits` and `downloads` in `RelayBrowser.sqlite` on `source_message`, keeping HTTP 200 and state COMPLETE. The download GUID and station match PNG text chunks (`DownloadGUID`, `Station`) on a scanner image with `CaptureState` FINAL. That gives capture `CAP-F69D7BBA0C`. In `relay_link.pcap` we parsed UDP packets sent from 192.0.2.30 with 48100 as either port. They are JSON, and the `ACK` event for that capture and station gives the ACK ID plus the volume and record tag.

### 4. Confirm the durable write (collections 08 and 09)
`field_recorder.img` is FAT12 with 512-byte sectors and clusters, 224 root entries and 9-sector FATs, so the root directory is sectors 19 to 32 and data starts at sector 33. Each `*.REC` entry fits in one cluster at `(33 + cluster - 2) * 512`. The REC with state COMMITTED and the same volume, tag and capture is `REC-498A4C4B2F` with journal `JR-9A589E77BF`. A COMMITTED row in `archive_audit.sqlite` with that record and journal gives the bundle ID, revision and document SHA-256.

### 5. Rebuild the document (collection 10)
`recovery_catalog.csv` lists several alternative fragments per index for the bundle. We tried every combination in index order and kept the one whose SHA-256 matches the audit row. The revision 10 reconstruction of `BND-FD06446135` is JSON with archive key `AK-6D62D1450D`.

### 6. Pick the snapshot and closure (collections 11 to 13)
In `immutable_catalog.sqlite` we took the latest VERIFIED snapshot for that key and revision created before the blackout at 2034-09-17T20:00:00Z. Its member in `sealed_registers.zip` is `M-CC6B1CD9.json`, whose SHA-256 matches, with manifest `MAN-4D43AA2C13`. In `closure_review.csv`, filtered on that manifest and member hash, only `CL-0B39B69950` has ACCEPTED from both MEDICAL_REVIEW and GATE_REVIEW. The other closure was withdrawn.

### Traps
- `RUN-FA01307E75` has no matching durable archive commit.
- `RUN-7726212902` rebuilds a document, but neither of its closures has gate approval.
- Workstation timestamps are local and must be corrected with the calibration offset before comparing them with reader events.
- The catalogue also holds historical, draft and post-blackout snapshots. Only the last verified pre-blackout one counts.
