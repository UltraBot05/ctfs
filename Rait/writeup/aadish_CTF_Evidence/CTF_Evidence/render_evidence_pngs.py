from pathlib import Path
from textwrap import wrap

from PIL import Image, ImageDraw, ImageFont


OUT = Path(__file__).resolve().parent
W, H = 1600, 900
BG = "#0B1020"
PANEL = "#121A2B"
PANEL2 = "#182338"
TEXT = "#E7EDF7"
MUTED = "#9BA9BE"
BLUE = "#78AFFF"
GREEN = "#93E6B5"
LINE = "#2A3A55"


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    path = Path("C:/Windows/Fonts") / name
    return ImageFont.truetype(str(path), size)


SANS = font("segoeui.ttf", 28)
SANS_BOLD = font("segoeuib.ttf", 42)
SMALL = font("segoeui.ttf", 21)
MONO = font("consola.ttf", 26)
MONO_BOLD = font("consolab.ttf", 27)


def text_lines(draw: ImageDraw.ImageDraw, x: int, y: int, lines: list[tuple[str, str]], width: int) -> int:
    """Draw typed lines, wrapping to the given pixel width. Return next y."""
    for value, kind in lines:
        current_font = MONO if kind == "mono" else SANS
        color = GREEN if kind == "flag" else (BLUE if kind == "accent" else TEXT)
        words = value.split(" ")
        built = ""
        wrapped: list[str] = []
        for word in words:
            trial = word if not built else built + " " + word
            if draw.textlength(trial, font=current_font) <= width:
                built = trial
            else:
                if built:
                    wrapped.append(built)
                built = word
        if built:
            wrapped.append(built)
        for row in wrapped:
            draw.text((x, y), row, font=current_font, fill=color)
            y += 39 if kind == "mono" else 43
        y += 12
    return y


def render(challenge: str, page: str, subtitle: str,
           cards: list[tuple[str, list[tuple[str, str]]]], filename: str,
           command: str) -> None:
    image = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((52, 42, W - 52, 156), radius=24, fill=PANEL, outline=LINE, width=2)
    draw.text((82, 57), "RAIT CTF  /  REVERSE ENGINEERING", font=SMALL, fill=BLUE)
    draw.text((82, 84), f"{challenge}  —  {page}", font=SANS_BOLD, fill=TEXT)

    draw.text((72, 192), subtitle, font=SANS, fill=MUTED)
    y = 246
    for title, rows in cards:
        # Estimate height from wrapped content so each sheet stays within the canvas.
        inner_width = W - 176
        temp = ImageDraw.Draw(image)
        wrapped_count = 0
        for value, kind in rows:
            current_font = MONO if kind == "mono" else SANS
            built = ""
            for word in value.split(" "):
                trial = word if not built else built + " " + word
                if temp.textlength(trial, font=current_font) <= inner_width:
                    built = trial
                else:
                    wrapped_count += 1
                    built = word
            if built:
                wrapped_count += 1
        box_h = max(170, 104 + wrapped_count * 43 + len(rows) * 10)
        draw.rounded_rectangle((72, y, W - 72, y + box_h), radius=22, fill=PANEL2, outline=LINE, width=2)
        draw.text((104, y + 25), title.upper(), font=SMALL, fill=BLUE)
        text_lines(draw, 104, y + 69, rows, inner_width)
        y += box_h + 24

    footer_y = H - 92
    draw.line((72, footer_y - 22, W - 72, footer_y - 22), fill=LINE, width=2)
    draw.text((72, footer_y), "REPRODUCE", font=SMALL, fill=BLUE)
    draw.text((230, footer_y - 2), command, font=MONO, fill=TEXT)
    image.save(OUT / filename, format="PNG", optimize=True)


render(
    "First Boot", "Evidence 1 / 2", "Artifact identification and extracted boot-sector data",
    [("Locate the relevant record", [
        ("README label: 83c7c1d2a8", "mono"),
        ("shipping.csv match: build B14fb / tern, LBA 0x14fb", "body"),
        ("Selected sector: 512 bytes; BIOS signature 55 aa", "body"),
        ("Table at sector offset 0x1ee:", "body"),
        ("f0fae4edd5d8c395cb64692228104918", "mono"),
    ])],
    "First_Boot_01_artifact.png", "python .\\First_Boot_reproduce.py",
)

render(
    "First Boot", "Evidence 2 / 2", "Reverse the byte check and verify the recovered value",
    [("Reverse the transform", [
        ("input[i] = table[i] XOR ((0xc6 + 7*i) mod 256)", "mono"),
        ("Recovered access code: 6706713b5ae121a7", "accent"),
        ("Flag: RAITCTF{6706713b5ae121a7}", "flag"),
    ])],
    "First_Boot_02_decode_flag.png", "python .\\First_Boot_reproduce.py",
)

render(
    "Pocket Lock", "Evidence 1 / 2", "Match the bundled ROM and read the verifier structure",
    [("Identify the ROM", [
        ("README serial: e553aceffc", "mono"),
        ("catalog.csv match: offset 0x205400; 266-byte ROM; rack R15", "body"),
        ("CHIP-8 load address: 0x200", "body"),
        ("Verifier compares each key XOR immediate; accepted key = pairwise XOR.", "body"),
    ])],
    "Pocket_Lock_01_rom_match.png", "python .\\Pocket_Lock_reproduce.py",
)

render(
    "Pocket Lock", "Evidence 2 / 2", "Recover the key sequence and follow the success branch",
    [("Decode and confirm", [
        ("5A^5B 25^2E 98^95 DC^D2 EB^EB 9C^91", "mono"),
        ("3A^35 C0^CE 11^1A FE^F1 A6^A2 F2^FF", "mono"),
        ("Key nibbles: 01 0B 0D 0E 00 0D 0F 0E 0B 0F 04 0D", "mono"),
        ("Input sequence: 1BDE0DFEBF4D; VC stays zero; 3C00 reaches OPEN.", "body"),
        ("Flag: RAITCTF{1BDE0DFEBF4D}", "flag"),
    ])],
    "Pocket_Lock_02_keys_flag.png", "python .\\Pocket_Lock_reproduce.py",
)

render(
    "Doomsday", "Evidence 1 / 2", "Locate the encrypted block and identify the decode routine",
    [("Static analysis", [
        ("Target: x86-64 ELF; no execution required", "body"),
        ("Encrypted block: .rodata VA 0x60c0, length 31 bytes", "body"),
        ("6f0502061a342115014de0e1ceecafc5c6ebd9f2f9bd88bad68a8689326c72", "mono"),
        ("Disassembly at 0x29c0–0x29e7 applies a per-byte XOR transform.", "body"),
    ])],
    "Doomsday_01_ciphertext.png", "python .\\Doomsday_reproduce.py",
)

render(
    "Doomsday", "Evidence 2 / 2", "Apply the transform and verify the decoded flag",
    [("Decode and confirm", [
        ("plain[i] = encrypted[i] XOR ((7*i + 0x3d) & 0xff)", "mono"),
        ("Decoded bytes form the flag:", "body"),
        ("RAITCTF{t1ck_t0ck_b00m_d3fus3d}", "flag"),
    ])],
    "Doomsday_02_decode_flag.png", "python .\\Doomsday_reproduce.py",
)

render(
    "Blind Machine", "Evidence 1 / 2", "Recover the per-cell key and WebAssembly transform",
    [("Extract the renderer inputs", [
        ("ELF .rodata table: 40 little-endian uint16 values at file offset 0x31c0", "body"),
        ("renderer.wasm implements: ((x XOR 0x5a17) * 0x045d9f3b) mod 2^32", "mono"),
        ("Then rotate left 11, add 0x9e37, and keep the low 16 bits.", "body"),
        ("Cell seed = (((group + 1) * 33) + index * 23 + 0x45) XOR table[index]", "mono"),
        ("group = index // 10; four plates contribute ten cells each.", "body"),
    ])],
    "Blind_Machine_01_renderer.png", "python .\\Blind_Machine_reproduce.py",
)

render(
    "Blind Machine", "Evidence 2 / 2", "Convert the 40 glyphs into the flag body",
    [("Decode and confirm", [
        ("glyph = wasm(seed) XOR (index * 0x53 + group * 11)", "mono"),
        ("Each glyph's low six bits index the standard Base64 alphabet.", "body"),
        ("ObGHth2nO6RCidoO4vximQDMAuyVpDOPEg2VfDtZ", "mono"),
        ("Flag: RAITCTF{ObGHth2nO6RCidoO4vximQDMAuyVpDOPEg2VfDtZ}", "flag"),
    ])],
    "Blind_Machine_02_decode_flag.png", "python .\\Blind_Machine_reproduce.py",
)

print("Wrote PNG evidence sheets:")
for path in sorted(OUT.glob("*.png")):
    print(f"{path.name}\t{path.stat().st_size} bytes")
