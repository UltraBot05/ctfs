# RAIT-CTF 2.0

Team **D3f4ult3rs** solved 26 challenges. All of them are written up in one document:

- [PDF](D3f4ult3rs_RAITCTF2_Writeup.pdf)
- [Word](D3f4ult3rs_RAITCTF2_Writeup.docx)

Team placing: top 10 (8th). Individual ranking: UltraBot05 placed 11th. AI assistance was used for scripting and help.

## Folders

- `chall/<challenge>/` style handout files and the challenge description live under `chal/`.
- `writeup/docx_sections/` has one short write-up per challenge, plus `build_docx.py`, which builds the Word document from them (needs `python-docx` and `Pillow`).
- `writeup/assets/` has the screenshots embedded in the document.
- Some handouts are untrusted binaries. Run them in a VM. A few oversized challenge files (a 4 GB disk image, the 524 MB Obscura container, the Lighthouse archives) were left out to keep the repo small; the write-ups describe them.
- The live challenge servers were run by the organisers and may be offline.

## Challenges

Each name opens the write-up section, which contains the flag. "files" opens the challenge folder. The handle is who solved it.

**OSINT**

- [GeoOSINT - Challenge 2](writeup/docx_sections/challenge-2.md) ([files](chal/GeoOSINT%20-%20Challenge%202)) - UltraBot05
- [OSINT - Dead Weight](writeup/docx_sections/dead-weight.md) ([files](chal/OSINT%20-%20Dead%20Weight)) - UltraBot05
- [GeoOSINT - Grocery Shopping](writeup/docx_sections/grocery-shopping.md) ([files](chal/GeoOSINT%20-%20Grocery%20Shopping)) - UltraBot05
- [GeoOSINT - Petrol 110](writeup/docx_sections/petrol-110.md) ([files](chal/GeoOSINT%20-%20Petrol%20110)) - UltraBot05
- [OSINT - The Empty Chair](writeup/docx_sections/empty-chair.md) ([files](chal/The%20Empty%20Chair)) - UltraBot05
- [OSINT - The Fourteenth Frame](writeup/docx_sections/fourteenth-frame.md) ([files](chal/OSINT%20-%20The%20Fourtennth%20Frame)) - UltraBot05

**Cryptography**

- [Crypto - Glitchbox](writeup/docx_sections/glitchbox.md) ([files](chal/Cryp%20-%20Glitchbox)) - UltraBot05
- [Crypto - Obscura](writeup/docx_sections/obscura.md) ([files](chal/Cryp%20-%20Obscura)) - UltraBot05
- [Crypto - Old Backup](writeup/docx_sections/old-backup.md) ([files](chal/Cryp%20-%20Old%20Backup)) - Google
- [Crypto - Wrong Number](writeup/docx_sections/wrong-number.md) ([files](chal/Cryp%20-%20Wrong%20Number)) - d3f4ult3r

**Forensics**

- [Forensics - Carbon Copy](writeup/docx_sections/carbon-copy.md) ([files](chal/Forensice%20-%20Carbon%20Copy)) - d3f4ult3r
- [Forensics - Cold Storage](writeup/docx_sections/cold-storage.md) ([files](chal/Foren%20-%20Cold%20Storage)) - UltraBot05
- [Forensics - Dead Drop](writeup/docx_sections/dead-drop.md) ([files](chal/Forensi%20-%20Dead%20Drop)) - UltraBot05
- [Forensics - Ghost Queue](writeup/docx_sections/ghost-queue.md) ([files](chal/Foren%20-%20Ghost%20Queue)) - d3f4ult3r
- [Forensics - Lighthouse Keeper](writeup/docx_sections/lighthouse-keeper.md) ([files](chal/Forensice%20-%20Lighthouse%20Keeper)) - UltraBot05
- [Forensics - Redacted](writeup/docx_sections/redacted.md) ([files](chal/Forensice%20-%20Redacted)) - d3f4ult3r

**Reverse Engineering**

- [Rev - Ancient Script](writeup/docx_sections/ancient-script.md) ([files](chal/Rev%20-%20Ancient%20Script)) - z3ro
- [Rev - Blind Machine](writeup/docx_sections/blind-machine.md) ([files](chal/Rev%20-%20Blind%20Machine)) - z3ro
- [Rev - Doomsday](writeup/docx_sections/doomsday.md) ([files](chal/Rev%20-%20Doomsday)) - Google
- [Rev - First Boot](writeup/docx_sections/first-boot.md) ([files](chal/Rev%20-%20First%20Boot)) - Google
- [Rev - Pocket Lock](writeup/docx_sections/pocket-lock.md) ([files](chal/Rev%20-%20Pocket%20Lock)) - Google

**Web**

- [Web - Containment Breach](writeup/docx_sections/containment-breach.md) ([files](chal/Web%20-%20Containment%20Breach)) - d3f4ult3r
- [Web - nested](writeup/docx_sections/nested.md) ([files](chal/Web%20-%20nested)) - UltraBot05
- [Web - Quote Unquote](writeup/docx_sections/quote-unquote.md) ([files](chal/Web%20-%20Quote%20Unquote)) - d3f4ult3r
- [Web - The Blind Monitor](writeup/docx_sections/blind-monitor.md) ([files](chal/Web%20-%20The%20Blind%20Monitor)) - d3f4ult3r

**Miscellaneous**

- [Misc - Shattered](writeup/docx_sections/shattered.md) ([files](chal/Shattered)) - UltraBot05

## License

The write-ups and solver code are under the [MIT License](../LICENSE). It does not cover the files under `chal/` or the challenge descriptions. Those belong to the RAIT-CTF organisers and are here so the write-ups can be followed. If you own one and want it removed, open an issue.
