# BypassCTF 2026-27 — write-up coverage ledger

Team: Buff Jesus. 86 solved (green) challenges. This ledger records, per challenge,
whether the flag was independently reproduced from the handout files, or accepted as
green without offline reproduction, and why.

Status key:
- `REPRO` reproduced offline this verification pass (solver re-run, flag matched write-up)
- `REPRO-prior` reproduced in the earlier verification session
- `GREEN` accepted because it scored green; not reproducible from files here (reason given)
- `PARTIAL` method reproduced offline, final step needs a live service
- `GAP` green on the board but the write-up on disk is unfinished (no flag)
- `UNSOLVED` not solved by the team (excluded, not ours to submit)

Counts: 59 reproduced (26 this pass incl. 1 partial, 32 prior, + Boston Ash via fork) · 27 green/not-offline · 0 gaps · 4 unsolved.

## Cryptography (16, all covered)

| Challenge | Status | Flag |
|---|---|---|
| Half a Key | REPRO | `BYPASS_CTF{c0ppersm1th_sees_th3_h4lf_y0u_h1d}` |
| number station | REPRO | `BYPASS_CTF{sm00th_ord3rs_sp1ll_th3_wh0le_s3cr3t}` |
| Forbidden Signal | REPRO | `BYPASS_CTF{053407e2800721e405e47803e978b8a6}` |
| PALIMPSEST | REPRO | `BYPASS_CTF{the_quill_remembers_which_way_it_last_turned}` |
| Ferrite Cathedral | REPRO | `BYPASS_CTF{ferrite_cathedral_37dce52831380bc71f42511bdab8c12c}` |
| Obsidian Lattice | REPRO | `BYPASS_CTF{obsidian_lattice_585116ffe1087faf5185db9c00b2f23a}` |
| The Vaccine Courier | REPRO-prior | see write-up |
| Cordyceps Transmission | REPRO-prior | see write-up |
| The Shifting Transmission | REPRO-prior | see write-up |
| Salt Lake Cipher | REPRO-prior | see write-up |
| Firefly Archive | REPRO-prior | see write-up |
| When the Network Went Dark | REPRO-prior | see write-up |
| Marlene's Ledger | REPRO-prior | see write-up |
| The Last Ration | REPRO-prior | see write-up |
| Vantage | REPRO-prior | see write-up |
| The Broken Compass | REPRO-prior | see write-up |

## Forensics (17, all covered)

| Challenge | Status | Flag |
|---|---|---|
| Firefly Darkroom | REPRO | `BYPASS_CTF{wh47_7h3_l19h7_l3f7_83h1nd}` |
| Last Light Dispatch | REPRO | `BYPASS_CTF{last_light_dispatch_bc8fe783552f2afacf5b184c5fdb749d}` |
| Seattle Subway Echo | REPRO | `BYPASS_CTF{7h3_w4ll5_wh15p3r_84ck}` |
| The Silence of Fireflies | REPRO (glyphs read visually) | `BYPASS_CTF{YOU_CAN_TRUST_SPECTRO}` |
| crosstalk | REPRO-prior | see write-up |
| Quarantine Ward Six | REPRO-prior | see write-up |
| A Photograph for Sarah | REPRO-prior | see write-up |
| Greyhaven The Last Evacuation | REPRO-prior | see write-up |
| Ashen Testament | REPRO-prior | see write-up |
| Firefly Radio Silence | REPRO-prior | see write-up |
| FEDRA Blackout Logs | REPRO-prior | see write-up |
| WLF Courier Intercept | REPRO-prior | see write-up |
| Palimpsest Index | REPRO-prior | see write-up |
| Mercy's Last Resonance | REPRO-prior | see write-up |
| Joel's Tuning Fork | REPRO-prior | see write-up |
| WLF Midnight Dispatch | REPRO-prior | see write-up |
| Boston Ash Archive | REPRO (fork, all 20 layers) | `BYPASS_CTF{c1nd3r5_c4nn07_8ury_7ru7h}` |

## Steganography (8, all covered)

| Challenge | Status | Flag |
|---|---|---|
| The Ladder Tax | REPRO | `BYPASS_CTF{gr4v17y_h45_n0_jur15d1c710n}` |
| The Drawer Ledger | REPRO | `BYPASS_CTF{l457_5p00n_54v3d_c1v1l1z4710n}` |
| Dead Air Hymn | REPRO | `BYPASS_CTF{dead_air_hymn_1d946854842a069aa56e4dec90da72fb}` |
| Nocturne Relay | REPRO | `BYPASS_CTF{nocturne_relay_155faf4e66694bf62f8d6094d2c275e6}` |
| The Brick Tax | REPRO (write-up lacks literal flag; add it) | `BYPASS_CTF{0n3_p3bbl3_07h3r_w4y_70_v1c70ry}` |
| The Breath we lost | REPRO | `BYPASS_CTF{endure_and_survive}` |
| The Last Exposure | REPRO | `BYPASS_CTF{th3_c4m3r4_n3v3r_bl1nk3d}` |
| The Colours We Lost | PARTIAL (words offline; coord needs what3words) | words `ironic.parties.soggy` -> `{18.607,73.875}` (confirm live) |

## Hardware (4, all covered)

| Challenge | Status | Flag |
|---|---|---|
| dead air | REPRO | `BYPASS_CTF{B4UD_R4T3_1S_NOT_G1V3N}` |
| The Last Witness | REPRO | `BYPASS_CTF{9a549df95f703b1ba88fcc1f1137edc48697ca629dc99dc12a2ce4c726b2729f}` |
| Feral Circuit | REPRO (108 sub-answers trusted) | `BYPASS_CTF{feral_circuit_73fbfc602356d5cc79253748c5511ec1}` |
| firefly pager | REPRO | `BYPASS_CTF{F0LLOW_THE_C4LL_GR4PH}` |

## Reverse Engineering (6, all covered)

| Challenge | Status | Flag |
|---|---|---|
| Pittsburgh Checkpoint | REPRO | `BYPASS_CTF{7h3_8r0k3n_9473_r3m3m83r5}` |
| Jackson Gatekeeper | REPRO-prior | see write-up |
| Saint Mary's Circuit | REPRO-prior | see write-up |
| tweaked | REPRO-prior | see write-up |
| Emergency interlock | REPRO-prior | `BYPASS_CTF{0n3_m0r3_h34r78347}` |
| Hollow Automaton | REPRO-prior | see write-up |

## Miscellaneous (covered + excluded)

| Challenge | Status | Flag / reason |
|---|---|---|
| Silver Lake Supply Run | REPRO | `BYPASS_CTF{0n3_m0r3_m1l3_83f0r3_d4wn}` |
| Residual Signal | REPRO | `BYPASS_CTF{DUSK_F4LLS_TW1CE}` |
| Butter+Flyyy | REPRO-prior | see write-up |
| Seraphite Headcount | REPRO-prior | see write-up |
| Cordyceps Census | REPRO-prior | see write-up |
| Firefly Infected Trials | REPRO-prior | see write-up |
| Winter Protocol | REPRO-prior | see write-up |
| The Reservoir Crossing | REPRO-prior | see write-up |
| Dead air II | GREEN (live terminal game; flag is instance-hashed) | `BYPASS_CTF{l00k_f0r_th3_l1ght_2681223f8e107bd48991f56509b8737dd3a61ca27262cf5e}` |
| The Hidden Dungeon | GREEN (per-seed instance; needs cubiomes C build) | `BYPASS_CTF{aab9812637086383aa7f5dd8c363443a}` |
| The Last Retry | GREEN (live web game lastretry.isdf.tech) | `BYPASS_CTF{e2621e83763cad62ce2ae36f6c51}` |
| Triple Threat | GREEN (live web gauntlet) | `BYPASS_CTF{thr33_g4m3s_0n3_cr0wn_15df}` |

## Pwn (3) — all GREEN, flags remote-only (service was 20.207.193.56; now down)

| Challenge | Status | Flag |
|---|---|---|
| Cuttlefish | GREEN (remote-only; write-up complete, logic sound) | `BYPASS_CTF{ink_vm_r4w_curs0r_oob_st4ck_r0p_f93cff54}` |
| Obelisk | GREEN (remote-only; write-up complete, logic sound) | `BYPASS_CTF{0b3l1sk_c00k13_typ3_c0nfus10n_4bf63c49}` |
| Reliquary | GREEN (remote-only; write-up complete, logic sound) | `BYPASS_CTF{sl4b_uaf_d3r1v3d_l34ks_orw_345b817a}` |

## OSINT (11) — all GREEN; flags come from live web/social/manual OSINT, nothing to reproduce from files

Aster Meridian, Echoes of the Old World, Greedy Admins, Jackson's Lost Patrol, Left Behind,
Overlook Milepost, Quarantine Zone Perimeter, Sable Waypoint, The forgotten supply cache,
What Silence Conceals, Free Bonusssss (`BYPASS_CTF{F0LL0W_GuYS}` — follow-for-flag, IG story).
All flags are recorded in their write-ups.

## Web (5 in Web + 2 counted under Misc) — all GREEN; need the live target server (down)

Build Games, Internal Ops Panel, Lumora Marketplace, Need to Know, The Paper trail.
(The Last Retry and Triple Threat are web-type, listed under Misc above.)

## Sanity (1)

| Challenge | Status | Flag |
|---|---|---|
| Sanity Check | GREEN (free/sanity flag) | see write-up |

## Write-up-only (3) — GREEN, deliverable files not kept on disk, so not reproducible here

| Challenge | Status | Flag |
|---|---|---|
| Clockwork Requiem | GREEN (no .cvm on disk) | `BYPASS_CTF{clockwork_requiem_f38c7f1ac5e4b2e2c79f95b27d2120c6}` |
| WLF Roll Call | GREEN (csv not on disk) | `BYPASS_CTF{3v3ry_m1551n9_f4c3_m4773r3d}` |
| The Machine That Never Ran | GREEN (binary not on disk) | `BYPASS_CTF{the_machine_that_never_ran_remembers_who_moved_first}` |

## Unsolved (4) — excluded, not our write-ups

Coordinate World (Misc/Minecraft), Greedy Admins II (OSINT), Blackbox (Web), Continuum (Web).

## Action items before submission

1. Boston Ash Archive: SOLVED by fork. Flag `BYPASS_CTF{c1nd3r5_c4nn07_8ury_7ru7h}`; solver at writeup/boston_solver/run.py, method in writeup/boston_solver/METHOD.md. Fold into a full write-up during population.
2. The Colours We Lost: confirm `{18.607,73.875}` against what3words `ironic.parties.soggy` in a browser.
3. The Brick Tax: add the literal flag to its write-up (solver proves it).
4. Stale duplicate write-ups to overwrite with the correct copy: Ferrite Cathedral and The Last Witness (older copies say "Unsolved" / miss the FLAG line).
