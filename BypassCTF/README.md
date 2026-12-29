# BypassCTF 2026-27, Stage 1

Team Buff Jesus solved 86 challenges. All of them are written up in one document:

- [PDF](Buff_Jesus_BypassCTF_Stage1.pdf)
- [Word](Buff_Jesus_BypassCTF_Stage1.docx)

Download the PDF to use its "Here" links. GitHub's preview does not support links inside PDFs. The same links are in the challenge list below.

AI assistance was used for scripting and help.

## Folders

- `chall/<category>/<challenge>/` has the handout files and the challenge description.
- `writeup/` has our longer write-ups and the solvers we kept.
- `writeup/teammate/` has the write-ups my teammates drafted.
- `writeup/docx_sections/` has one short write-up per challenge, and `build_docx.py`, which builds the Word document from them (needs `python-docx`).

Some handouts are untrusted binaries. Run them in a VM. The live challenge servers were run by the organisers and may be offline.

## Challenges

Each name opens the write-up, which contains the flag. "files" opens the challenge folder, "full write-up" the longer version and "solver" the script.

**Sanity**

- [Sanity Check](writeup/docx_sections/sanity_check.md) ([files](chall/Sanity/Sanity%20Check)) ([full write-up](writeup/teammate/BYPASS%20CTF%20Sanity%20Check%20writeup.txt))

**Cryptography**

- [Cordyceps Transmission](writeup/docx_sections/cordyceps_transmission.md) ([files](chall/Cryptography/Cordyceps%20Transmission)) ([full write-up](writeup/Cordyceps_Transmission_Writeup.txt))
- [Ferrite Cathedral](writeup/docx_sections/ferrite_cathedral.md) ([files](chall/Cryptography/Ferrite%20Cathedral)) ([full write-up](writeup/Ferrite_Cathedral_Writeup.txt)) ([solver](chall/Cryptography/Ferrite%20Cathedral/Ferrite_Cathedral_Solver.zip))
- [Firefly Archive](writeup/docx_sections/firefly_archive.md) ([files](chall/Cryptography/Firefly%20Archive)) ([full write-up](writeup/teammate/Firefly_Archive.txt))
- [Forbidden Signal](writeup/docx_sections/forbidden_signal.md) ([files](chall/Cryptography/Forbidden%20Signal)) ([full write-up](writeup/Forbidden_Signal_Writeup.txt)) ([solver](writeup/Forbidden%20Signal))
- [Half a Key](writeup/docx_sections/half_a_key.md) ([files](chall/Cryptography/Half%20a%20key)) ([full write-up](writeup/Half_a_key_Writeup.txt)) ([solver](chall/Cryptography/Half%20a%20key/Half_a_key_Solver.py))
- [Marlene's Ledger](writeup/docx_sections/marlene_s_ledger.md) ([files](chall/Cryptography/Marlene%27s%20Ledger)) ([full write-up](writeup/marlene%27s%20ledger.txt)) ([solver](chall/Cryptography/Marlene%27s%20Ledger/solve_ledger.py))
- [number station](writeup/docx_sections/number_station.md) ([files](chall/Cryptography/number%20station)) ([full write-up](writeup/Number_Station_Writeup.txt)) ([solver](chall/Cryptography/number%20station/number_station_solver.py))
- [Obsidian Lattice](writeup/docx_sections/obsidian_lattice.md) ([files](chall/Cryptography/Obsidian%20Lattice)) ([full write-up](writeup/Obsidian%20Lattice.txt))
- [PALIMPSEST](writeup/docx_sections/palimpsest.md) ([files](chall/Cryptography/PALIMPSEST)) ([full write-up](writeup/palimpsest_writeup.txt))
- [Salt Lake Cipher](writeup/docx_sections/salt_lake_cipher.md) ([files](chall/Cryptography/Salt%20Lake%20Cipher)) ([full write-up](writeup/Salt_Lake_Cipher_Writeup.txt))
- [The Broken Compass](writeup/docx_sections/the_broken_compass.md) ([files](chall/Cryptography/The%20Broken%20Compass)) ([full write-up](writeup/The_Broken_Compass.txt))
- [The Last Ration](writeup/docx_sections/the_last_ration.md) ([files](chall/Cryptography/The%20Last%20Ration)) ([solver](writeup/last_ration_solver))
- [The Shifting Transmission](writeup/docx_sections/the_shifting_transmission.md) ([files](chall/Cryptography/The%20Shifting%20Transmission)) ([full write-up](writeup/The_Shifting_Transmission_writeup.txt))
- [The Vaccine Courier](writeup/docx_sections/the_vaccine_courier.md) ([files](chall/Cryptography/The%20Vaccine%20Courier)) ([full write-up](writeup/The_Vaccine_Courier.txt))
- [Vantage](writeup/docx_sections/vantage.md) ([files](chall/Cryptography/Vantage)) ([full write-up](writeup/vantage_writeup.txt)) ([solver](chall/Cryptography/Vantage/vantage_solve.py))
- [When the Network Went Dark](writeup/docx_sections/when_the_network_went_dark.md) ([files](chall/Cryptography/When%20the%20Network%20Went%20Dark)) ([full write-up](writeup/When_the_Network_Went_Dark_Writeup.txt)) ([solver](chall/Cryptography/When%20the%20Network%20Went%20Dark/When_the_Network_Went_Dark_Solver.py))

**Forensics**

- [A Photograph for Sarah](writeup/docx_sections/a_photograph_for_sarah.md) ([files](chall/Forensics/A%20Photograph%20for%20Sarah)) ([full write-up](writeup/sarah%20photo%20WRITEUP.txt))
- [Ashen Testament](writeup/docx_sections/ashen_testament.md) ([files](chall/Forensics/Ashen%20Testament)) ([full write-up](writeup/Ashen%20Testament%20-%20reproducible%20recovery.txt)) ([solver](chall/Forensics/Ashen%20Testament/ashen_solver.py))
- [Boston Ash Archive](writeup/docx_sections/boston_ash_archive.md) ([files](chall/Forensics/Boston%20Ash%20Archive)) ([full write-up](writeup/boston_solver/METHOD.md)) ([solver](writeup/boston_solver))
- [crosstalk](writeup/docx_sections/crosstalk.md) ([files](chall/Forensics/crosstalk)) ([full write-up](writeup/crosstalk_writeup.txt))
- [FEDRA Blackout Logs](writeup/docx_sections/fedra_blackout_logs.md) ([files](chall/Forensics/FEDRA%20Blackout%20Logs)) ([solver](writeup/fedra_solver))
- [Firefly Darkroom](writeup/docx_sections/firefly_darkroom.md) ([files](chall/Forensics/Firefly%20Darkroom)) ([full write-up](writeup/Firefly_Darkroom_Writeup.txt)) ([solver](chall/Forensics/Firefly%20Darkroom/Firefly_Darkroom_Solver.py))
- [Firefly Radio Silence](writeup/docx_sections/firefly_radio_silence.md) ([files](chall/Forensics/Firefly%20Radio%20Silence)) ([full write-up](writeup/Firefly_Radio_Silence_Writeup.txt)) ([solver](writeup/firefly_wip))
- [Greyhaven The Last Evacuation](writeup/docx_sections/greyhaven_the_last_evacuation.md) ([files](chall/Forensics/Greyhaven%20The%20Last%20Evacuation)) ([full write-up](writeup/teammate/Greyhaven_The_Last_Evacuation.txt))
- [Joel's Tuning Fork](writeup/docx_sections/joel_s_tuning_fork.md) ([files](chall/Forensics/Joel%27s%20Tuning%20Fork)) ([full write-up](writeup/Joels_Tuning_Fork_writeup.txt))
- [Last Light Dispatch](writeup/docx_sections/last_light_dispatch.md) ([files](chall/Forensics/Last%20Light%20Dispatch)) ([full write-up](writeup/Last_Light_Dispatch_Writeup.txt)) ([solver](chall/Forensics/Last%20Light%20Dispatch/last_light_dispatch_solver.py))
- [Mercy's Last Resonance](writeup/docx_sections/mercy_s_last_resonance.md) ([files](chall/Forensics/Mercy%27s%20Last%20Resonance)) ([solver](writeup/mercy_solver))
- [Palimpsest Index](writeup/docx_sections/palimpsest_index.md) ([files](chall/Forensics/Palimpsest%20Index)) ([full write-up](writeup/teammate/Palimpsest_Index.txt))
- [Quarantine Ward Six](writeup/docx_sections/quarantine_ward_six.md) ([files](chall/Forensics/Quarantine%20Ward%20Six)) ([full write-up](writeup/teammate/Quarantine%20Ward%20Six.txt))
- [Seattle Subway Echo](writeup/docx_sections/seattle_subway_echo.md) ([files](chall/Forensics/Seattle%20Subway%20Echo)) ([full write-up](writeup/Seattle_Subway_Echo_Writeup_Full.txt)) ([solver](writeup/Seattle%20Subway%20Echo))
- [The Silence of Fireflies](writeup/docx_sections/the_silence_of_fireflies.md) ([files](chall/Forensics/The%20Silence%20of%20Fireflies)) ([full write-up](writeup/The_Silence_of_Fireflies.txt))
- [WLF Courier Intercept](writeup/docx_sections/wlf_courier_intercept.md) ([files](chall/Forensics/WLF%20Courier%20Intercept)) ([full write-up](writeup/teammate/WLF%20Courier%20Intercept.txt))
- [WLF Midnight Dispatch](writeup/docx_sections/wlf_midnight_dispatch.md) ([files](chall/Forensics/WLF%20Midnight%20Dispatch)) ([full write-up](writeup/teammate/WLF_Midnight_Dispatch.txt)) ([solver](writeup/midnight_solver))
- [WLF Roll Call](writeup/docx_sections/wlf_roll_call.md) ([full write-up](writeup/Writeups_3/Writeups/WLF_Roll_Call.txt))

**Steganography**

- [Dead Air Hymn](writeup/docx_sections/dead_air_hymn.md) ([files](chall/Steganography/Dead%20Air%20Hymn)) ([full write-up](writeup/teammate/Dead_Air_Hymn.txt))
- [Nocturne Relay](writeup/docx_sections/nocturne_relay.md) ([files](chall/Steganography/Nocturne%20Relay)) ([full write-up](writeup/teammate/Nocturne_Relay.txt))
- [The Breath We Lost](writeup/docx_sections/the_breath_we_lost.md) ([files](chall/Steganography/The%20Breath%20we%20lost)) ([full write-up](writeup/The_Breath_We_Lost.md))
- [The Brick Tax](writeup/docx_sections/the_brick_tax.md) ([files](chall/Steganography/The%20Brick%20Tax)) ([full write-up](writeup/teammate/The%20Brick%20Tax.txt))
- [The Colours We Lost](writeup/docx_sections/the_colours_we_lost.md) ([files](chall/Steganography/The%20Colours%20We%20Lost)) ([full write-up](writeup/The_Colours_We_Lost_writeup.txt))
- [The Drawer Ledger](writeup/docx_sections/the_drawer_ledger.md) ([files](chall/Steganography/The%20Drawer%20Ledger)) ([full write-up](writeup/The_Drawer_Ledger_Writeup.txt))
- [The Ladder Tax](writeup/docx_sections/the_ladder_tax.md) ([files](chall/Steganography/The%20Ladder%20Tax)) ([solver](writeup/Writeups_3/Writeups/Ladder_Tax_Solved.zip))
- [The Last Exposure](writeup/docx_sections/the_last_exposure.md) ([files](chall/Steganography/The%20Last%20Exposure)) ([full write-up](writeup/The_Last_Exposure.txt))

**Reverse Engineering**

- [Clockwork Requiem](writeup/docx_sections/clockwork_requiem.md) ([full write-up](writeup/Clockwork%20Requiem.txt))
- [Emergency interlock](writeup/docx_sections/emergency_interlock.md) ([files](chall/Reverse%20Engineering/Emergency%20interlock)) ([full write-up](writeup/Emergency_Interlock_Writeup.txt))
- [Hollow Automaton](writeup/docx_sections/hollow_automaton.md) ([files](chall/Reverse%20Engineering/Hollow%20Automaton)) ([full write-up](writeup/teammate/Hollow_Automaton.txt))
- [Jackson Gatekeeper](writeup/docx_sections/jackson_gatekeeper.md) ([files](chall/Reverse%20Engineering/Jackson%20Gatekeeper)) ([full write-up](writeup/Jackson_Gatekeeper_Writeup.txt))
- [Pittsburgh Checkpoint](writeup/docx_sections/pittsburgh_checkpoint.md) ([files](chall/Reverse%20Engineering/Pittsburgh%20Checkpoint)) ([full write-up](writeup/Pittsburgh_Checkpoint_Writeup_Full.txt)) ([solver](writeup/Pittsburgh%20Checkpoint))
- [Saint Mary's Circuit](writeup/docx_sections/saint_mary_s_circuit.md) ([files](chall/Reverse%20Engineering/Saint%20Mary%27s%20Circuit)) ([full write-up](writeup/Saint_Marys_Circuit_Writeup.txt))
- [The Machine That Never Ran](writeup/docx_sections/the_machine_that_never_ran.md) ([full write-up](writeup/Writeups_3/Writeups/the_machine_that_never_ran.txt))
- [tweaked](writeup/docx_sections/tweaked.md) ([files](chall/Reverse%20Engineering/tweaked)) ([full write-up](writeup/tweaked_writeup.txt)) ([solver](chall/Reverse%20Engineering/tweaked/solve.py))

**Hardware**

- [dead air](writeup/docx_sections/dead_air.md) ([files](chall/Hardware/dead%20air)) ([full write-up](writeup/Dead_Air.txt))
- [Feral Circuit](writeup/docx_sections/feral_circuit.md) ([files](chall/Hardware/Feral%20Circuit)) ([full write-up](writeup/Feral_Circuit_Writeup.txt))
- [firefly pager](writeup/docx_sections/firefly_pager.md) ([files](chall/Hardware/firefly%20pager)) ([full write-up](writeup/Firefly_Pager.txt))
- [The Last Witness](writeup/docx_sections/the_last_witness.md) ([files](chall/Hardware/The%20Last%20Witness)) ([full write-up](writeup/teammate/The%20Last%20Witness.txt))

**Pwn**

- [Cuttlefish](writeup/docx_sections/cuttlefish.md) ([files](chall/Pwn/Cuttlefish)) ([full write-up](writeup/Cuttlefish.txt))
- [Obelisk](writeup/docx_sections/obelisk.md) ([files](chall/Pwn/Obelisk)) ([full write-up](writeup/Obelisk.txt))
- [Reliquary](writeup/docx_sections/reliquary.md) ([files](chall/Pwn/Reliquary)) ([full write-up](writeup/Reliquary-writeup.txt))

**Web**

- [Build Games](writeup/docx_sections/build_games.md) ([files](chall/Web/Build%20Games)) ([full write-up](writeup/build-games.md))
- [Internal Ops Panel](writeup/docx_sections/internal_ops_panel.md) ([files](chall/Web/Internal%20Ops%20Panel)) ([full write-up](writeup/Internal_Ops_Panel.txt))
- [Lumora Marketplace](writeup/docx_sections/lumora_marketplace.md) ([files](chall/Web/Lumora%20Marketplace)) ([full write-up](writeup/Lumora%20Marketplace%20-%20reproducible.txt))
- [Need to Know](writeup/docx_sections/need_to_know.md) ([files](chall/Web/Need%20to%20Know)) ([full write-up](writeup/Need_To_Know_Writeup.txt))
- [The Paper trail](writeup/docx_sections/the_paper_trail.md) ([files](chall/Web/The%20Paper%20trail)) ([full write-up](writeup/Paper_Trail_Writeup.txt))

**OSINT**

- [Aster Meridian](writeup/docx_sections/aster_meridian.md) ([files](chall/OSINT/Aster%20Meridian)) ([full write-up](writeup/Aster_Meridian_Writeup.md)) ([solver](writeup/Aster_Meridian_Solution_Bundle.zip))
- [Echoes of the Old World](writeup/docx_sections/echoes_of_the_old_world.md) ([files](chall/OSINT/Echoes%20of%20the%20Old%20World)) ([full write-up](writeup/echoes_of_the_old_world.md))
- [Greedy Admins](writeup/docx_sections/greedy_admins.md) ([files](chall/OSINT/Greedy%20Admins)) ([full write-up](writeup/teammate/greedy_admins.txt))
- [Jackson's Lost Patrol](writeup/docx_sections/jackson_s_lost_patrol.md) ([files](chall/OSINT/Jackson%27s%20Lost%20Patrol)) ([solver](writeup/Jacksons_Lost_Patrol_Solution_Bundle.zip))
- [Left Behind](writeup/docx_sections/left_behind.md) ([files](chall/OSINT/Left%20Behind)) ([full write-up](writeup/Left_Behind_writeup.txt))
- [Overlook Milepost](writeup/docx_sections/overlook_milepost.md) ([files](chall/OSINT/Overlook%20Milepost)) ([full write-up](writeup/Overlook_Milepost_Writeup.txt)) ([solver](chall/OSINT/Overlook%20Milepost/Overlook_Milepost_Solver.py))
- [Quarantine Zone Perimeter](writeup/docx_sections/quarantine_zone_perimeter.md) ([files](chall/OSINT/Quarantine%20Zone%20Perimeter)) ([full write-up](writeup/Quarantine_Zone_Perimeter_Writeup.txt))
- [Sable Waypoint](writeup/docx_sections/sable_waypoint.md) ([files](chall/OSINT/Sable%20Waypoint)) ([full write-up](writeup/Sable_Waypoint_Writeup.txt)) ([solver](writeup/sable_waypoint_solvers))
- [The forgotten supply cache](writeup/docx_sections/the_forgotten_supply_cache.md) ([files](chall/OSINT/The%20forgotten%20supply%20cache)) ([full write-up](writeup/The_Forgotten_Supply_Cache_Writeup.txt))
- [What Silence Conceals](writeup/docx_sections/what_silence_conceals.md) ([files](chall/OSINT/What%20Silence%20Conceals)) ([full write-up](writeup/What%20Silence%20Conceals.txt))

**Miscellaneous**

- [Butter+Flyyy](writeup/docx_sections/butter_flyyy.md) ([files](chall/Miscellaneous/Butter%2BFlyyy)) ([full write-up](writeup/teammate/Butter%2BFlyyy.txt))
- [Cordyceps Census](writeup/docx_sections/cordyceps_census.md) ([files](chall/Miscellaneous/Cordyceps%20Census)) ([full write-up](writeup/teammate/Cordyceps_Census.txt))
- [Dead air II](writeup/docx_sections/dead_air_ii.md) ([files](chall/Miscellaneous/Dead%20air%20II%20%282%29)) ([full write-up](writeup/dead_air_2.txt))
- [Firefly Infected Trials](writeup/docx_sections/firefly_infected_trials.md) ([files](chall/Miscellaneous/Firefly%20Infected%20Trials)) ([full write-up](writeup/Firefly_Infected_Trials_Writeup.txt))
- [Free Bonusssss](writeup/docx_sections/free_bonusssss.md) ([files](chall/Miscellaneous/Free%20Bonusssss)) ([full write-up](writeup/Free_Bonusssss_Writeup.txt))
- [Residual Signal](writeup/docx_sections/residual_signal.md) ([files](chall/Miscellaneous/Residual%20Signal)) ([full write-up](writeup/Residual_Signal_Writeup.txt))
- [Seraphite Headcount](writeup/docx_sections/seraphite_headcount.md) ([files](chall/Miscellaneous/Seraphite%20Headcount)) ([full write-up](writeup/Seraphite_Headcount_Writeup.txt))
- [Silver Lake Supply Run](writeup/docx_sections/silver_lake_supply_run.md) ([files](chall/Miscellaneous/Silver%20Lake%20SUpply%20Run)) ([full write-up](writeup/Silver_Lake_Supply_Run_Writeup.txt)) ([solver](writeup/silver_lake_solvers))
- [The Hidden Dungeon](writeup/docx_sections/the_hidden_dungeon.md) ([files](chall/Miscellaneous/The%20Hidden%20Dungeon)) ([full write-up](writeup/Hidden_Dungeon_Writeup.txt)) ([solver](writeup/Hidden%20Dungeon))
- [The Last Retry](writeup/docx_sections/the_last_retry.md) ([files](chall/Miscellaneous/The%20Last%20Retry)) ([full write-up](writeup/The%20Last%20Retry.txt))
- [The Reservoir Crossing](writeup/docx_sections/the_reservoir_crossing.md) ([files](chall/Miscellaneous/The%20Reservoir%20Crossing)) ([full write-up](writeup/The_Reservoir_Crossing_Writeup.txt)) ([solver](chall/Miscellaneous/The%20Reservoir%20Crossing/The_Reservoir_Crossing_Solver.py))
- [Triple Threat](writeup/docx_sections/triple_threat.md) ([files](chall/Miscellaneous/Triple%20Threat)) ([full write-up](writeup/triple_threat.txt))
- [Winter Protocol](writeup/docx_sections/winter_protocol.md) ([files](chall/Miscellaneous/Winter%20Protocol)) ([full write-up](writeup/Winter_Protocol_Writeup.txt)) ([solver](chall/Miscellaneous/Winter%20Protocol/winter_protocol_solver.py))

## License

The write-ups and solver code are under the [MIT License](../LICENSE). It does not cover the files in `chall/` or the challenge descriptions. Those belong to the BypassCTF organisers and are here so the write-ups can be followed. If you own one and want it removed, open an issue.
