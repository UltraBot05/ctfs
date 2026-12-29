# Operation Sleepwalker: findings for the grader form

The flag token is issued by the grader. It is not in the evidence package. All times are UTC unless noted.
Reproduce with `python -I scripts/solve.py`.

## What happened
| Item | Value |
|---|---|
| Host / user | LGX-CR-LT03 / croche (Camille Roche) |
| Lure | "Your NAGS 2026 speaker kit" from speakers@nags-summit.example, 2026-10-26 13:05:00 |
| Look-alike domain | nags-summit.example (the real one is nagsummit.example) |
| Download | Speaker_Kit_NAGS2026.zip, 2026-10-26 13:09:52, from cdn.genome-viz.example |
| Implant | version.dll, side-loaded by NAGS_SlideStudio.exe (%LOCALAPPDATA%\NAGS\SlideStudio) |
| Implant SHA-256 | b7c8a124bebed7b6b3a6c395a2665f38c65c0118479f676f56b77a6ab2da801c |
| Persistence | HKCU Run value `SlideStudioTray` |
| Implant INIT (its own journal) | 2026-10-26 13:11:40, consistent with the USN journal |
| First C2 contact in the capture | 2026-10-26 07:58:14 (hello), first beacon 08:13:14. **Conflicts with the install time, see below** |
| C2 | cdn.genome-viz.example, 203.0.113.58:80, /api/v2/hello and /api/v2/journal, every 900 s |
| Backup C2 (obfuscated string) | backup-cdn.genome-viz.example |
| Real journal | Edge cache file f_00a3c1 (136 records) |
| K_journal | 5ad9a629b3bea2426883135a19cf01960b3d3c5ca599bca62f9c5766bea799af |
| Exfil session X-Edge-Ref | 59bcc45453b0689929691eb9d6ddc70d (session 4) |
| Exfil K_session | 0d96a5c5f91f14035adfe97cd9cef114129188bf03de572c4ddfa7cefdb29621 |

K_journal = HKDF-SHA256(ikm = UTF-16LE(MachineGuid) + LE32(volume serial 3E2D2ED6), salt = 3a9f41c7d8e2b0640155aa9e77c31d02, info = "jrnl").

**Unexplained conflict:** the capture holds a C2 hello and 20 valid beacons from *before* the lure email, download and implant drop. The hello even precedes the DHCP lease (07:58:30) and VPN session (07:59:02). It may be an artefact of how the challenge was generated, but the evidence does not prove that. It only matters for a form field about first beacon or initial compromise; the theft timeline is unaffected.

## Timeline of the theft
| UTC | Boston (EDT, UTC-4) | Event |
|---|---|---|
| 10-29 01:20:00 to 01:23:15 | 10-28 21:20:00 to 21:23:15 | 14 files staged into ~df3a21.tmp |
| 10-29 01:24:10 | 10-28 21:24:10 | First chunk (#0) sent |
| 10-29 01:58:10 to 02:05:50 | 10-28 21:58:10 to 22:05:50 | VPN down: chunks #61-#83 sent directly from 192.168.40.117 |
| 10-29 02:46:23.8 | 10-28 22:46:23.8 | Last chunk (#117) sent |
| 10-29 02:49:00 | 10-28 22:49:00 | Staging file zeroed and deleted |

- Sent: 118 chunks of 64 KiB = **7,733,248 bytes**, one stored zip holding 14 files.
- In the capture: 95 chunks (6,225,920 bytes). Missing: 23 chunks (1,507,328 bytes).

Clock model: the journal counts 100 ns ticks since boot (2026-10-26 07:58:14), **excluding sleep**. Three sleeps came before the theft, 44005.4 + 40535.5 + 34995.4 = 119,536.3 s. Adding them back matches the network sensor for all 337 posts.

## Files
All 14 files in C:\Data\ORPHEON left the organisation. Their SHA-256 values are in the solver output.

**Recoverable from the capture (11, hashes match):** orpheon_README.txt, cohort_manifest.csv, phenotypes_core.tsv, sample_sheet_batch1.csv, chr1_subset.vcf, chr7_subset.vcf, chr13_subset.vcf, clinical_notes_2026.csv, variant_calls_summary.tsv, qc_metrics.json, consent_register.csv

**Not recoverable from the capture (3, entirely inside the VPN gap):** chrX_subset.vcf, mitochondrial_variants.vcf, cohort_crossref.csv

Default answer for "which can still be recovered": the **11** above. Footnote: the originals of all 14 are still on the laptop disk and match the staged hashes. The three missing ones contain random-looking bytes there, not readable VCF/CSV text.

## Traps
- `LGX{a051bd62eed38322621ad519}` is planted, in the PowerShell history and at the end of journal f_00b2d4. That journal uses the hardcoded key from version.dll, sleep-inclusive ticks, and claims the VPN address for every chunk.
- Boston was **5 h** behind Lyon that week, not 6 h.
- The laptop clock was fine: corrections never exceeded 0.21 s.
- Event ID 1 comes from two providers. Only Power-Troubleshooter rows are wakes; Kernel-General rows are time syncs.
- The 2.1 GB SFTP transfer was approved (DTR-2231) and is not the theft.
- The NAGS Companion app is described as official and store-signed. Nothing links it to the C2.
