# Screenshot provenance / how to reproduce

The old package contained graphics rendered from terminal text and a rendered DOCX page; they were **not** real screenshots. Those have been excluded from this replacement package.

The two PNG files in `screenshots/` are unedited full-desktop screen captures made using the `scrot` utility of a Linux Xvfb virtual desktop:

- `01_terminal_live_execution.png`: real xterm window showing the Python solver being executed against the supplied `dead-drop.zip` (exit status 0).
- `02_recovered_v6_in_libreoffice.png`: real LibreOffice Writer window displaying the extracted `evidence/Kittiwake_TermSheet_v6.docx`.

These are authentic captures of our analysis environment—not your Windows desktop, not RAITCTF submission acceptance screens, and not evidence that the CTF platform has accepted the candidate.

## Recreate your own screenshots (for submission)

1. Put `dead-drop.zip` and `solve.py` in the same directory, install Python 3.10+, `cryptography` (`python -m pip install cryptography`), and `zstd`.
2. Run `python solve.py dead-drop.zip recovered` in a visible Windows Terminal or WSL window. With the verified output and flag visible, press `Win + Shift + S` and save the first screenshot.
3. Open `recovered/Kittiwake_TermSheet_v6.docx` in Microsoft Word or LibreOffice. Make sure the title and escrow reference are visible, then use `Win + Shift + S` and save the second screenshot.
4. If the organizers require **successful submission**, capture the RAITCTF accepted-flag page as your final screenshot instead of the document screen. This can only be done after successful submission; we have not fabricated it.

## Notes

- Do not run the malicious Windows executable recovered from the PCAP. Only run the supplied Python **analysis** script.
- The flag in the writeup remains a locally verified *candidate* until RAITCTF accepts it.
