# Dead Drop
category: Forensics
board: Forensics
points: 200
author:
file: dead-drop.zip
flag: RAITCTF{r4ng3s_k3yl0g_dr1p6516}

## Description
The handout is a packet capture (`dead_drop.pcap.zst`) with a README and SHA256SUMS, asking for the claim code tied to Project Kittiwake's draft takeover term sheet, the one the board had in hand that night.

## Solution
### Overview
Two drafts of the term sheet were stolen, so the capture has to be peeled layer by layer to decide which one was printed. The deciding evidence is an unencrypted printer log.

### 1. Decrypt the updater config
Workstation `10.40.0.37` pulls `hx_update.zip` from a CDN in three HTTP 206 ranges. Reassembling them gives a ZIP with an encrypted `hx.cfg`. The DHCP hostname `Fin-WS07`, uppercased and SHA-256 hashed, is the AES-CBC key. The config holds campaign `r4ng3s`, a task-server key, a diagnostic XOR key, a DNS alphabet and the exfil zone.

### 2. Decrypt the first two beacons
A diagnostic upload XORed with the diagnostic key unpacks a TAR with TLS 1.3 secrets. Those decrypt the command server's HTTPS traffic, whose task payloads are AES-CBC encrypted again. The second beacon carries task 41 for `Q4_Forecast_draft_v3.docx` with tag `k3yr1g`, plus a rekey command that updates the diagnostic key. Stopping here produces the rejected flag.

### 3. Recover the third beacon
A small DNS session XORed with the new diagnostic key yields a second TLS keylog, which unlocks the third beacon. Task 43 states that task 41 pulled the forecast, not the sheet, that 41's tag and escrow are void, and that the broker only pays for the copy printed for the board. It then provides both drafts:

| Task | Document | Broker tag |
|---|---|---|
| 42 | Kittiwake_TermSheet_v7.docx | k3yb0x |
| 47 | Kittiwake_TermSheet_v6.docx | k3yl0g |

### 4. Rebuild both drafts
Each DNS stream carries sequenced chunks. The per-task key is an HMAC over the session id and broker tag. XOR decrypting, inflating and checking GZip and DOCX CRCs rebuilds both documents, choosing the last observed copy of poisoned chunks. v7's escrow is `dr1p6207` and v6's escrow is `dr1p6516`. v7 even says it supersedes v6, but the broker wants the printed one.

### 5. Check which draft was printed
The capture has unencrypted printer telemetry on port 80. Inflating the GZip bodies shows two jobs by `j.halvard`: v7 was `canceled-by-user` with 0 pages, and v6 `completed` with 6 pages. v6 is the printed sheet, so the answer uses task 47, tag `k3yl0g` and escrow `dr1p6516`.

![The solver decrypts the three C2 beacons and reads the printer jobs for both drafts. | v7 was canceled with 0 pages and v6 completed with 6, so v6 is the printed sheet.](../assets/Forensi - Dead Drop/01_actual_terminal_solver_000.png)

![The recovered Kittiwake term sheet v6 open in LibreOffice Writer. | Its escrow reference confirms the printed draft the broker pays for.](../assets/Forensi - Dead Drop/02_actual_libreoffice_v6.png)

### Traps
- Stopping at the second beacon gives `RAITCTF{r4ng3s_k3yr1g_dr1p3893}`, a decoy. The accepted flag uses the `k3yl0g` branch.
- The newer v7 draft looks right because it supersedes v6, but it was never printed.
