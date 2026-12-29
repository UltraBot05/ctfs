"""Builds Buff_Jesus_BypassCTF_Stage1.docx from the per-challenge .md files in this folder,
laid out like the official BypassCTF write-up (one challenge per page, Description / File /
Solution / Result). Usage: python -X utf8 build_docx.py [out.docx] [name.md ...]
With names given, only those sections are built (for previews)."""
import re
import sys
from pathlib import Path
from urllib.parse import quote

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

HERE = Path(__file__).parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent.parent / "Buff_Jesus_BypassCTF_Stage1.docx"
ONLY = set(sys.argv[2:])
REPO = "https://github.com/UltraBot05/ctfs"
CHALL = HERE.parent.parent / "chall"
TEAM = "Buff Jesus"
SANS, MONO = "Consolas", "Consolas"  # matches the PathLock report
INK = RGBColor(0x1A, 0x1A, 0x1A)
GREY = RGBColor(0x8C, 0x8C, 0x8C)
LINK = RGBColor(0x1F, 0x6F, 0x6B)     # teal, not Word's default hyperlink blue
CODE_BG, CODE_FG = "2B2B2B", RGBColor(0xDD, 0xDD, 0xDD)
CATS = ["Sanity", "Cryptography", "Forensics", "Steganography", "Reverse Engineering",
        "Hardware", "Pwn", "Web", "OSINT", "Miscellaneous"]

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


def handout_url(s):
    """GitHub URL of the challenge's folder under chall/, or None if we kept no handout."""
    key = lambda t: re.sub(r"[^a-z0-9]", "", re.sub(r"\(\d+\)$", "", t).lower())
    for d in CHALL.glob("*/*"):
        if d.is_dir() and key(d.name) == key(s["title"]):
            return f"{REPO}/tree/main/BypassCTF/chall/{quote(d.parent.name)}/{quote(d.name)}"
    return None


def parse(path):
    text = path.read_text(encoding="utf-8")
    title = re.search(r"^# (.+)$", text, re.M).group(1).strip()
    meta = dict(re.findall(r"^(category|points|author|file|flag|full|solver):[ \t]*(.*)$", text, re.M))
    desc = re.search(r"^## Description\s*$(.*?)^## Solution\s*$", text, re.M | re.S)
    sol = re.search(r"^## Solution\s*$(.*)", text, re.M | re.S)
    return {"title": title, **{k: v.strip() for k, v in meta.items()},
            "desc": desc.group(1).strip() if desc else "", "sol": sol.group(1).strip() if sol else "",
            "src": path.name}


# ------------------------------------------------------------------ load and check
files = [p for p in sorted(HERE.glob("*.md")) if p.name != "STYLE_SPEC.md" and (not ONLY or p.name in ONLY)]
secs = [parse(p) for p in files]
problems = [f"{s['src']}: missing {k}" for s in secs for k in ("category", "flag") if not s.get(k)]
skipped = [s for s in secs if s.get("flag") and "..." in s["flag"]]  # placeholder flag: leave out, report
for s in skipped:
    print(f"skipped {s['src']}: placeholder flag")
secs = [s for s in secs if s not in skipped]
problems += [f"{s['src']}: malformed flag: {s['flag']}" for s in secs  # one real flag is BYPASS{...}
             if s.get("flag") and not re.fullmatch(r"(?i)BYPASS(_CTF)?\{.+\}", s["flag"])]
problems += [f"{s['src']}: unknown category {s['category']!r}" for s in secs if s.get("category") not in CATS]
if problems:
    sys.exit("fix these first:\n  " + "\n  ".join(problems))
secs.sort(key=lambda s: (CATS.index(s["category"]), s["title"].lower()))

# ------------------------------------------------------------------ footer: page number, right
fp = sec.footer.paragraphs[0]
for pos in (Inches(3.25), Inches(6.5)):  # the Footer style's default centre/right stops
    fp.paragraph_format.tab_stops.add_tab_stop(pos, WD_TAB_ALIGNMENT.CLEAR)
fp.paragraph_format.tab_stops.add_tab_stop(Inches(6.5), WD_TAB_ALIGNMENT.RIGHT)
r = fp.add_run(f"{TEAM}, BypassCTF 2026-27 Stage 1\t"); r.font.size = Pt(9); r.font.color.rgb = GREY
for kind, txt in (("begin", None), (None, "PAGE"), ("end", None)):
    r = fp.add_run(); r.font.size = Pt(9); r.font.color.rgb = GREY
    if kind:
        f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), kind); r._r.append(f)
    else:
        it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = txt; r._r.append(it)

# ------------------------------------------------------------------ title page
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(4)
r = p.add_run("BYPASS CTF (Online) - Stage 1 Write-up"); r.bold = True; r.font.size = Pt(22)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(18)
r = p.add_run(f"Team {TEAM}"); r.font.size = Pt(14)
para(f"{len(secs)} challenges. Each one starts on its own page with the challenge description, a link "
     "to the handout files, our solution and the flag. Code shown here is the part of each solver that "
     "matters. AI assistance was used for scripting and help. The longer write-ups and the solvers "
     "we kept are in the repository:")
hyperlink(doc.add_paragraph(), f"{REPO}/tree/main/BypassCTF/writeup", f"{REPO}/tree/main/BypassCTF/writeup")
table(["#", "Category", "Challenge", "Flag"],
      [[str(i), s["category"], s["title"], s["flag"]] for i, s in enumerate(secs, 1)],
      widths=[0.35, 1.25, 1.9, 3.0], size=8, caption="Solved challenges")

# ------------------------------------------------------------------ challenges
cat, n = None, 0
for s in secs:
    new_cat = s["category"] != cat
    if new_cat:
        cat, n = s["category"], 0
        # one Word section per category, so the header can carry its name (footer stays linked)
        header = doc.add_section(WD_SECTION.NEW_PAGE).header
        header.is_linked_to_previous = False
        hp = header.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r = hp.add_run(cat); r.bold = True; r.font.size = Pt(10); r.font.color.rgb = GREY
        doc.add_heading(cat, level=1)
    n += 1
    h = doc.add_heading(f"{n}. {s['title']}", level=2)
    h.paragraph_format.page_break_before = not new_cat  # a break paragraph can spill and leave a blank page
    label("Challenge Description:", before=4)
    for block in re.split(r"\n\s*\n", s["desc"]):
        if block.strip():
            para(" ".join(x.strip() for x in block.splitlines()))
    files_ = s.get("file", "")
    p = label("File: ")
    url = handout_url(s)
    if files_ and files_.lower() != "none" and not url:
        print("no handout folder:", s["title"])
        r = p.add_run(f"{files_} (handout not kept)"); r.font.size = Pt(11); r.bold = False
    elif files_ and files_.lower() != "none":
        hyperlink(p, url, "Here", size=14)
        p2 = para(files_, size=9, after=2); p2.runs[0].font.color.rgb = GREY
    else:
        r = p.add_run("none (live service)"); r.font.size = Pt(11); r.bold = False
    for key, name in (("full", "Full write-up: "), ("solver", "Solver: ")):
        if s.get(key):
            kind = "tree" if (HERE.parent.parent / s[key]).is_dir() else "blob"
            hyperlink(label(name, before=4), f"{REPO}/{kind}/main/BypassCTF/{quote(s[key])}", "Here", size=14)
    label("Solution:")
    body(s["sol"])
    label("Result", before=12)
    p = doc.add_paragraph(); p.add_run("Flag : ").bold = True
    p.add_run(s["flag"])

doc.core_properties.title = "BypassCTF 2026-27 Stage 1 write-up"
doc.core_properties.author = TEAM
doc.core_properties.last_modified_by = TEAM
doc.core_properties.comments = ""
doc.save(OUT)
print(f"saved {OUT} ({len(secs)} sections)")
