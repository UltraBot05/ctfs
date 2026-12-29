"""Builds D3f4ult3rs_RAITCTF2_Writeup.docx from the per-challenge .md files in this folder.
Layout copied from our BypassCTF write-up, plus RAIT's rules: "Category - Name" headings,
screenshots with a 2-line explanation, FLAG: line at the end, index instead of a flag table. Usage: python -X utf8 build_docx.py [out.docx] [name.md ...]
With names given, only those sections are built (for previews)."""
import re
import sys
from pathlib import Path
import tempfile

from PIL import Image

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

HERE = Path(__file__).parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent.parent / "D3f4ult3rs_RAITCTF2_Writeup.docx"
ONLY = set(sys.argv[2:])
TEAM = "D3f4ult3rs"
MEMBERS = [("UltraBot05", "Abhigyan"), ("d3f4ult3r", "Abhishek"), ("z3ro", "Anshuman"), ("Google", "Aadish")]
# who solved each challenge (by section title), shown top-left of its page
SOLVERS = {
    "Challenge 2": "UltraBot05", "Grocery Shopping": "UltraBot05", "Petrol 110": "UltraBot05",
    "Dead Weight": "UltraBot05", "The Fourteenth Frame": "UltraBot05", "The Empty Chair": "UltraBot05",
    "Glitchbox": "UltraBot05", "Obscura": "UltraBot05", "Cold Storage": "UltraBot05",
    "Lighthouse Keeper": "UltraBot05", "Dead Drop": "UltraBot05", "Shattered": "UltraBot05", "nested": "UltraBot05",
    "The Blind Monitor": "d3f4ult3r", "Containment Breach": "d3f4ult3r", "Quote Unquote": "d3f4ult3r",
    "Wrong Number": "d3f4ult3r", "Carbon Copy": "d3f4ult3r", "Redacted": "d3f4ult3r", "Ghost Queue": "d3f4ult3r",
    "Ancient Script": "z3ro", "Blind Machine": "z3ro",
    "Doomsday": "Google", "First Boot": "Google", "Pocket Lock": "Google", "Old Backup": "Google",
}
TMP = Path(tempfile.mkdtemp())  # downscaled copies of big screenshots
SANS, MONO = "Consolas", "Consolas"  # matches the PathLock report
INK = RGBColor(0x1A, 0x1A, 0x1A)
GREY = RGBColor(0x8C, 0x8C, 0x8C)
LINK = RGBColor(0x1F, 0x6F, 0x6B)     # teal, not Word's default hyperlink blue
CODE_BG, CODE_FG = "2B2B2B", RGBColor(0xDD, 0xDD, 0xDD)
CATS = ["OSINT", "Cryptography", "Forensics", "Reverse Engineering", "Web", "Miscellaneous"]

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
    setattr(sec, side, Inches(1))


def set_font(style, font, size, bold=None, color=INK):
    """Explicit font and colour, with Word's theme font/colour links removed."""
    style.font.name, style.font.size, style.font.color.rgb = font, Pt(size), color
    if bold is not None:
        style.font.bold = bold
    rpr = style.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rpr.append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), font)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        rf.attrib.pop(qn(a), None)


st = doc.styles
set_font(st["Normal"], SANS, 10)
st["Normal"].paragraph_format.space_after = Pt(6)
st["Normal"].paragraph_format.line_spacing = 1.15
set_font(st["List Bullet"], SANS, 10)
for name, size, before, after in (("Heading 1", 16, 0, 10), ("Heading 2", 16, 6, 10),
                                  ("Heading 3", 13, 12, 4)):
    s = st[name]
    set_font(s, SANS, size, True)
    s.font.italic = False
    pf = s.paragraph_format
    pf.space_before, pf.space_after, pf.keep_with_next = Pt(before), Pt(after), True
for name in ("Heading 1", "Heading 2"):
    st[name].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
st["Heading 1"].font.small_caps = True
st["Heading 1"].font.bold = False


def shade(el, fill):
    pr = el.get_or_add_tcPr() if el.tag == qn("w:tc") else el.get_or_add_pPr()
    sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), fill)
    pr.append(sh)


def runs(p, text, size=None):
    """`code` (Consolas) and **bold** spans inside a line."""
    for part in re.split(r"(`[^`]+`|\*\*[^*]+\*\*)", text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            r = p.add_run(part[2:-2]); r.bold = True
        elif part.startswith("`") and part.endswith("`") and len(part) > 2:
            r = p.add_run(part[1:-1]); r.font.name = MONO
        else:
            r = p.add_run(part)
        if size:
            r.font.size = Pt(size)
    return p


def para(text, size=None, after=None):
    p = runs(doc.add_paragraph(), text, size)
    if after is not None:
        p.paragraph_format.space_after = Pt(after)
    return p


def label(text, before=10):
    """Bold 14 pt section labels: Challenge Description:, File:, Solution:, Result."""
    p = doc.add_paragraph(); r = p.add_run(text); r.bold = True; r.font.size = Pt(14)
    pf = p.paragraph_format
    pf.space_before, pf.space_after, pf.keep_with_next = Pt(before), Pt(4), True
    return p


def hyperlink(p, url, text, size=None):
    rid = p.part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
                           is_external=True)
    link = OxmlElement("w:hyperlink"); link.set(qn("r:id"), rid)
    r = OxmlElement("w:r"); rpr = OxmlElement("w:rPr")
    c = OxmlElement("w:color"); c.set(qn("w:val"), str(LINK)); rpr.append(c)
    u = OxmlElement("w:u"); u.set(qn("w:val"), "single"); rpr.append(u)
    if size:
        sz = OxmlElement("w:sz"); sz.set(qn("w:val"), str(int(size * 2))); rpr.append(sz)
    r.append(rpr); t = OxmlElement("w:t"); t.text = text; t.set(qn("xml:space"), "preserve"); r.append(t)
    link.append(r); p._p.append(link)


def code(lines):
    """Dark block, light Consolas text, like the official PDF's code boxes."""
    # a shaded one-cell table: paragraph shading leaves white seams between lines in Word's PDF export
    t = doc.add_table(rows=1, cols=1); t.autofit = False
    cell = t.rows[0].cells[0]; cell.width = Inches(6.5); shade(cell._tc, CODE_BG)
    p = cell.paragraphs[0]
    lines = [""] + lines + [""]  # blank first/last line as padding
    for i, ln in enumerate(lines):
        r = p.add_run(ln)
        r.font.name, r.font.size, r.font.color.rgb = MONO, Pt(9.5), CODE_FG
        if i < len(lines) - 1:
            r.add_break()
    p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1.0
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def table(headers, rows, widths=None, size=9, caption=None):
    if caption:
        c = doc.add_paragraph(); r = c.add_run(caption); r.bold = True
        c.paragraph_format.keep_with_next = True; c.paragraph_format.space_after = Pt(3)
    t = doc.add_table(rows=1, cols=len(headers)); t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    for i, h in enumerate(headers):
        cell = t.rows[0].cells[i]; cell.text = ""
        runs(cell.paragraphs[0], h, size).paragraph_format.space_after = Pt(0)
        for r in cell.paragraphs[0].runs:
            r.bold = True
        shade(cell._tc, "D9D9D9")
    trpr = t.rows[0]._tr.get_or_add_trPr(); th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trpr.append(th)
    for row in rows:
        cells = t.add_row().cells
        for i in range(len(headers)):
            cells[i].text = ""
            pp = cells[i].paragraphs[0]; runs(pp, row[i] if i < len(row) else "", size)
            pp.paragraph_format.space_after = Pt(0); pp.paragraph_format.line_spacing = 1.0
    if widths is None:  # share 6.5 in by the longest cell in each column
        longest = [max([len(headers[i])] + [len(r[i]) if i < len(r) else 0 for r in rows]) for i in range(len(headers))]
        weight = [min(max(n, 1.5 * len(headers[i]) + 3, 8), 60) for i, n in enumerate(longest)]
        widths = [6.5 * w / sum(weight) for w in weight]
    for row in t.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Inches(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def body(md):
    """Renders the Solution markdown (subset described in STYLE_SPEC.md)."""
    lines, i, buf = md.splitlines(), 0, []

    def flush():
        if buf:
            para(" ".join(s.strip() for s in buf)); buf.clear()

    while i < len(lines):
        s = lines[i].strip()
        if s.startswith("```"):
            flush(); i += 1; block = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block.append(lines[i].rstrip()); i += 1
            code(block)
        elif s.startswith("|"):
            flush(); rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                    rows.append(cells)
                i += 1
            if rows:
                table(rows[0], rows[1:])
            continue
        elif s.startswith("!["):
            flush(); m = re.fullmatch(r"!\[(.*)\]\((.+)\)", s); image(m.group(2), m.group(1))
        elif s.startswith("### "):
            flush(); doc.add_heading(s[4:].strip(), level=3)
        elif re.match(r"[-*] ", s):
            flush(); p = runs(doc.add_paragraph(style="List Bullet"), s[2:]); p.paragraph_format.space_after = Pt(3)
        elif re.match(r"\d+\. ", s):
            flush(); p = para(s); pf = p.paragraph_format
            pf.left_indent, pf.first_line_indent, pf.space_after = Inches(0.35), Inches(-0.25), Pt(3)
        elif not s:
            flush()
        else:
            buf.append(s)
        i += 1
    flush()


def image(path, caption):
    """Screenshot centred at page width (max 5 in tall), then RAIT's explanation: one grey line
    per '|'-separated part of the caption."""
    src = (HERE / path).resolve()
    im = Image.open(src)
    im = im.convert("RGB") if im.mode not in ("RGB", "L") else im
    im.thumbnail((1800, 4000))  # keeps the docx small; 1800 px is still sharp at 6.5 in
    out = TMP / f"{len(list(TMP.iterdir()))}.png"; im.save(out)
    w = min(6.5, 5.0 * im.width / im.height)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True; p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(3)
    p.add_run().add_picture(str(out), width=Inches(w))
    lines = [x.strip() for x in caption.split("|") if x.strip()]
    for i, ln in enumerate(lines):
        c = runs(doc.add_paragraph(), ln, 9); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in c.runs:
            r.font.color.rgb = GREY
        c.paragraph_format.space_after = Pt(10 if i == len(lines) - 1 else 0)
        c.paragraph_format.keep_with_next = i < len(lines) - 1


def bookmark(p, name, bid):
    st_ = OxmlElement("w:bookmarkStart"); st_.set(qn("w:id"), str(bid)); st_.set(qn("w:name"), name)
    en = OxmlElement("w:bookmarkEnd"); en.set(qn("w:id"), str(bid))
    p._p.insert(1, st_); p._p.append(en)


def field(p, instr, size=None):
    for kind, txt in (("begin", None), (None, instr), ("separate", None), (None, "#"), ("end", None)):
        r = p.add_run()
        if size:
            r.font.size = Pt(size)
        if kind:
            f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), kind); r._r.append(f)
        elif txt == "#":
            r.text = "#"  # placeholder; Word fills the real number on update
        else:
            it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = txt; r._r.append(it)


def internal_link(p, anchor, text, size=None):
    link = OxmlElement("w:hyperlink"); link.set(qn("w:anchor"), anchor)
    r = OxmlElement("w:r"); rpr = OxmlElement("w:rPr")
    c = OxmlElement("w:color"); c.set(qn("w:val"), str(LINK)); rpr.append(c)
    if size:
        sz = OxmlElement("w:sz"); sz.set(qn("w:val"), str(int(size * 2))); rpr.append(sz)
    r.append(rpr); t = OxmlElement("w:t"); t.text = text; t.set(qn("xml:space"), "preserve"); r.append(t)
    link.append(r); p._p.append(link)


def parse(path):
    text = path.read_text(encoding="utf-8")
    title = re.search(r"^# (.+)$", text, re.M).group(1).strip()
    meta = dict(re.findall(r"^(category|board|points|author|file|flag):[ \t]*(.*)$", text, re.M))
    desc = re.search(r"^## Description\s*$(.*?)^## Solution\s*$", text, re.M | re.S)
    sol = re.search(r"^## Solution\s*$(.*)", text, re.M | re.S)
    return {"title": title, **{k: v.strip() for k, v in meta.items()},
            "desc": desc.group(1).strip() if desc else "", "sol": sol.group(1).strip() if sol else "",
            "src": path.name}


# ------------------------------------------------------------------ load and check
files = [p for p in sorted(HERE.glob("*.md")) if p.name != "STYLE_SPEC.md" and (not ONLY or p.name in ONLY)]
secs = [parse(p) for p in files]
problems = [f"{s['src']}: missing {k}" for s in secs for k in ("category", "flag") if not s.get(k)]
problems += [f"{s['src']}: malformed flag: {s['flag']}" for s in secs  # Fourteenth Frame's is RAIT{...}
             if s.get("flag") and not re.fullmatch(r"RAIT(CTF)?\{.+\}", s["flag"])]
problems += [f"{s['src']}: unknown category {s['category']!r}" for s in secs if s.get("category") not in CATS]
problems += [f"{s['src']}: no screenshot" for s in secs if "![" not in s["sol"]]
problems += [f"{s['src']}: no solver mapped for {s['title']!r}" for s in secs if s["title"] not in SOLVERS]
problems += [f"{s['src']}: missing image {m}" for s in secs
             for m in re.findall(r"^!\[.*\]\((.+)\)\s*$", s["sol"], re.M) if not (HERE / m).exists()]
if problems:
    sys.exit("fix these first:\n  " + "\n  ".join(problems))
secs.sort(key=lambda s: (CATS.index(s["category"]), s["title"].lower()))
for i, s in enumerate(secs):
    s["heading"] = f"{s.get('board') or s['category']} - {s['title']}"
    s["anchor"] = f"chal_{i + 1}"

# ------------------------------------------------------------------ footer: team left, page number right
fp = sec.footer.paragraphs[0]
for pos in (Inches(3.25), Inches(6.5)):  # the Footer style's default centre/right stops
    fp.paragraph_format.tab_stops.add_tab_stop(pos, WD_TAB_ALIGNMENT.CLEAR)
fp.paragraph_format.tab_stops.add_tab_stop(Inches(6.5), WD_TAB_ALIGNMENT.RIGHT)
r = fp.add_run(f"{TEAM}, RAIT-CTF 2.0\t"); r.font.size = Pt(9); r.font.color.rgb = GREY
for kind, txt in (("begin", None), (None, "PAGE"), ("end", None)):
    r = fp.add_run(); r.font.size = Pt(9); r.font.color.rgb = GREY
    if kind:
        f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), kind); r._r.append(f)
    else:
        it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = txt; r._r.append(it)

# ------------------------------------------------------------------ title page
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(4)
r = p.add_run("RAIT-CTF 2.0 Write-up"); r.bold = True; r.font.size = Pt(22)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(18)
r = p.add_run(f"Team {TEAM}"); r.font.size = Pt(14)
table(["Handle", "Member"], [[h, n or "-"] for h, n in MEMBERS], widths=[2.0, 2.0], size=10, caption="Team members")
para("Team placing: top 10 (8th). Individual ranking: UltraBot05 placed 11th.")
para(f"{len(secs)} challenges solved. Each one starts on its own page with the challenge description, "
     "our solution, screenshots with a short explanation of what each shows, and the flag at the end. "
     "Code shown here is the part of each solver that matters. AI assistance was used for scripting and help.")

# ------------------------------------------------------------------ index (no flags), own page
p = doc.add_paragraph(); r = p.add_run("Index"); r.bold = True; r.font.size = Pt(14)
p.paragraph_format.space_after = Pt(6); p.paragraph_format.keep_with_next = True
p.paragraph_format.page_break_before = True  # index starts on its own page so it fits on one
cat = None
for s in secs:
    if s["category"] != cat:
        cat = s["category"]
        p = doc.add_paragraph(); r = p.add_run(cat); r.bold = True; r.font.size = Pt(10)
        p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(1); p.paragraph_format.keep_with_next = True
    p = doc.add_paragraph(); pf = p.paragraph_format
    pf.left_indent = Inches(0.25); pf.space_after = Pt(0)
    pf.tab_stops.add_tab_stop(Inches(6.5), WD_TAB_ALIGNMENT.RIGHT, 1)  # 1 = dot leader
    internal_link(p, s["anchor"], s["heading"], size=10)
    p.add_run("\t").font.size = Pt(10)
    field(p, f"PAGEREF {s['anchor']} \\h", size=10)

# ------------------------------------------------------------------ challenges
cat = None
for i, s in enumerate(secs):
    new_cat = s["category"] != cat
    if new_cat:
        cat = s["category"]
        # one Word section per category, so the header can carry its name (footer stays linked)
        header = doc.add_section(WD_SECTION.NEW_PAGE).header
        header.is_linked_to_previous = False
        hp = header.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r = hp.add_run(cat); r.bold = True; r.font.size = Pt(10); r.font.color.rgb = GREY
        doc.add_heading(cat, level=1)
    # solver name, top-left, leads the challenge page (carries the break so the heading stays centred)
    sp = doc.add_paragraph(); r = sp.add_run(f"Solved by {SOLVERS[s['title']]}")
    r.font.size = Pt(9); r.font.color.rgb = GREY
    sp.paragraph_format.space_after = Pt(0); sp.paragraph_format.keep_with_next = True
    sp.paragraph_format.page_break_before = not new_cat  # a break paragraph can spill and leave a blank page
    h = doc.add_heading(s["heading"], level=2)
    bookmark(h, s["anchor"], i + 1)
    meta = " | ".join(x for x in (s.get("points") and f"{s['points']} pts", s.get("author") and f"author: {s['author']}") if x)
    if meta:
        m = para(meta, size=9, after=2); m.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in m.runs:
            r.font.color.rgb = GREY
    label("Challenge Description:", before=4)
    for block in re.split(r"\n\s*\n", s["desc"]):
        if block.strip():
            para(" ".join(x.strip() for x in block.splitlines()))
    files_ = s.get("file", "")
    p = label("File: ")
    r = p.add_run(files_ if files_ and files_.lower() != "none" else "none (live service)")
    r.font.size = Pt(11); r.bold = False
    label("Solution:")
    body(s["sol"])
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(12)
    r = p.add_run("FLAG: "); r.bold = True; r.font.size = Pt(12)
    r = p.add_run(s["flag"]); r.font.size = Pt(12)

# Word refreshes the index page numbers (PAGEREF) when the file is opened
upd = OxmlElement("w:updateFields"); upd.set(qn("w:val"), "true"); doc.settings.element.append(upd)
doc.core_properties.title = "RAIT-CTF 2.0 write-up"
doc.core_properties.author = TEAM
doc.core_properties.last_modified_by = TEAM
doc.core_properties.comments = ""
doc.save(OUT)
print(f"saved {OUT} ({len(secs)} sections)")
