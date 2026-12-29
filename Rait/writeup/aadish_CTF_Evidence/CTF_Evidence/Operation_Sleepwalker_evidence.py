from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


OUT = Path(__file__).resolve().parent
W, H = 1600, 900
BG, PANEL, CARD, LINE = "#0B1020", "#121A2B", "#182338", "#2A3A55"
TEXT, MUTED, BLUE, GREEN, AMBER = "#E7EDF7", "#9BA9BE", "#78AFFF", "#93E6B5", "#FFC978"
SANS = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 25)
TITLE = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 40)
SMALL = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 20)
MONO = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 22)


def split_lines(draw, value, font, width):
    words = value.split(" ")
    result = []
    line = ""
    for word in words:
        trial = word if not line else line + " " + word
        if draw.textlength(trial, font=font) <= width:
            line = trial
            continue
        if line:
            result.append(line)
        if draw.textlength(word, font=font) <= width:
            line = word
            continue
        piece = ""
        for char in word:
            if draw.textlength(piece + char, font=font) > width and piece:
                result.append(piece)
                piece = char
            else:
                piece += char
        line = piece
    if line:
        result.append(line)
    return result


def render(page, subtitle, cards, filename):
    image = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((52, 38, W - 52, 142), radius=22, fill=PANEL, outline=LINE, width=2)
    draw.text((82, 52), "RAIT CTF  /  FORENSICS", font=SMALL, fill=BLUE)
    draw.text((82, 77), "Operation Sleepwalker  —  " + page, font=TITLE, fill=TEXT)
    draw.text((72, 165), subtitle, font=SANS, fill=MUTED)

    y = 210
    for card_title, rows in cards:
        inner_w = W - 190
        prepared = []
        for value, kind in rows:
            font = MONO if kind in ("mono", "flag", "warning") else SANS
            prepared.append((split_lines(draw, value, font, inner_w), kind, font))
        line_count = sum(len(lines) for lines, _, _ in prepared)
        card_h = max(155, 68 + line_count * 31 + len(rows) * 7)
        draw.rounded_rectangle((72, y, W - 72, y + card_h), radius=20, fill=CARD, outline=LINE, width=2)
        draw.text((102, y + 18), card_title.upper(), font=SMALL, fill=BLUE)
        text_y = y + 52
        for lines, kind, font in prepared:
            color = GREEN if kind == "flag" else AMBER if kind == "warning" else TEXT
            for line in lines:
                draw.text((102, text_y), line, font=font, fill=color)
                text_y += 31
            text_y += 6
        y += card_h + 15

    draw.line((72, H - 66, W - 72, H - 66), fill=LINE, width=2)
    draw.text((72, H - 49), "REPRODUCE", font=SMALL, fill=BLUE)
    draw.text((210, H - 49), "python .\\Operation_Sleepwalker_reproduce.py", font=MONO, fill=TEXT)
    image.save(OUT / filename, format="PNG", optimize=True)


render(
    "Evidence 1 / 2",
    "Derive the journal key, authenticate the C2 records, and place the transfer on the UTC timeline.",
    [
        ("Disk and key", [
            ("E01 SHA-256 matches the acquisition log; reconstructed NTFS image: 100,663,296 bytes.", "body"),
            ("MachineGuid 7f3c1e9a-2b64-4d18-9a55-6e0c1d2f4b87; volume serial low 32 bits 3e2d2ed6.", "mono"),
            ("version.dll salt XOR 0x5a + HKDF-SHA256 info=jrnl derives K_journal:", "body"),
            ("5ad9a629b3bea2426883135a19cf01960b3d3c5ca599bca62f9c5766bea799af", "mono"),
        ]),
        ("Authenticated network activity", [
            ("5 X-Edge-Ref session salts; 332 authenticated POSTs (237 idle beacons + 95 file chunks).", "body"),
            ("cdn.genome-viz.example / 203.0.113.58:80; chunk burst 2026-10-29 01:24:10–02:46:23.823 UTC.", "mono"),
            ("95 × 65,536 bytes = 6,225,920 captured bytes; sequence numbers 103–125 are missing.", "body"),
            ("The 2026-10-27 2.1-GB SFTP is approved DTR-2231 public reference data.", "body"),
        ]),
    ],
    "Operation_Sleepwalker_01_key_timeline.png",
)

render(
    "Evidence 2 / 2",
    "Separate what the PCAP proves from what the acquired disk still contains.",
    [
        ("File recovery", [
            ("The exfil ZIP declares 14 ORPHEON files. Eleven pass CRC from captured packet bytes.", "body"),
            ("chrX_subset.vcf, mitochondrial_variants.vcf, and cohort_crossref.csv overlap the sequence gap.", "body"),
            ("All 14 local files are intact in the E01 and match their declared ZIP CRCs.", "flag"),
            ("The PCAP gap cannot establish whether the three missing chunks reached the server.", "warning"),
        ]),
        ("Deleted artifact and token", [
            ("Deleted ~df3a21.tmp: 262,144 bytes; its acquired contents are all zeroes.", "body"),
            ("Host history contains one untrusted token-shaped value; the grader rejected its wrapper.", "warning"),
            ("No accepted flag was recovered from the supplied disk and packet capture.", "warning"),
            ("The acquisition log mentions memory capture, but no raw memory image is in the package.", "body"),
        ]),
    ],
    "Operation_Sleepwalker_02_recovery_and_flag.png",
)

print("Wrote exactly two Operation Sleepwalker evidence PNGs.")
