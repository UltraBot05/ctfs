# Section spec for D3f4ult3rs_RAITCTF2_Writeup.docx

One markdown file per challenge in this folder. `build_docx.py` turns them into the DOCX,
so stick to this format exactly. Same house style as our BypassCTF write-up.

## File format

```
# <Challenge name as on the board>
category: <OSINT | Cryptography | Forensics | Reverse Engineering | Web | Miscellaneous>
board: <the board's own category label: GeoOSINT, OSINT, Crypto, Forensics, Rev, Web, Misc>
points: <number, or blank if unknown>
author: <challenge author, or blank>
file: <handout file name(s), comma separated, or none>
flag: RAITCTF{...}

## Description
<challenge description copied verbatim from chal/<folder>/desc.md (drop the "Files",
"Flag", "Submit flag" UI lines and the title). If desc.md is empty, one plain sentence
saying what was handed out.>

## Solution
<body, see rules>
```

The heading printed is "<board> - <name>" (RAIT's required "Category-challenge name").

## Markdown the builder understands

- `### Heading` for each step (sentence case, e.g. `### 1. Rebuild the stripes`)
- plain paragraphs separated by a blank line
- `- item` bullets and `1. item` numbered lists
- fenced code blocks with ``` (keep each under ~15 lines)
- `inline code` and **bold** inside a line (bold sparingly)
- simple pipe tables (`| a | b |` with a `|---|---|` row)
- images, on a line of their own:
  `![First line of explanation. | Second line of explanation.](../assets/<chal folder>/<file>)`
  The part before `|` and the part after it become the two caption lines under the image.
Nothing else: no nested lists, no HTML, no `####`.

## Screenshots (RAIT rule, strict)

- At least one image per challenge, ideally the decisive step and the flag.
- Only images that already exist in `../assets/<chal folder>/`. Never invent or edit one.
- Every image gets exactly two caption lines: line 1 says what the screenshot shows,
  line 2 says why it matters for the solve. Each line one short sentence (under ~90 chars).
- Put each image right after the step it proves, not in a pile at the end.

## How the solution is laid out

1. `### Overview`: one short paragraph. What the handout is, what the trick is.
2. `### 1. ...`, `### 2. ...`: the steps someone new follows to get the flag. Each step is a
   few sentences plus, where it helps, the one decisive snippet (key computation, command
   or parameter), not a whole solver.
3. A formula or rule gets its own `###` heading, then the formula, then one line on why.
4. Optional `### Traps`: bullets for decoys and things that cost time.
5. Long chained challenges: one table of stages instead of a heading per stage.
6. Do not print the flag in the body text or in a caption's prose beyond what the screenshot
   shows; the builder prints `FLAG:` at the end.

Target length: 200 to 600 words of prose per challenge. Huge ones may go to ~900 with a table.

## Writing rules (strict)

- Plain and direct. No themed storytelling, no game lore beyond one line.
- Only facts from our write-ups, solvers, screenshots and handout files. Never invent values,
  offsets or keys. If a step was done live and can't be shown, say so in one line.
- No em dashes or en dashes. Use periods or commas. Straight quotes only. No emojis.
- No AI words: crucial, delve, leverage, utilize, robust, seamless, pivotal, showcase,
  underscore, intricate, landscape, tapestry, testament, additionally, furthermore, notably.
- No "not just X, but Y", no forced groups of three, no "serves as", no filler
  ("it is important to note", "in order to"), no closing summary lines.
- Active voice, past or present tense, "we" for the team. Whole sentences with articles.
- Sentence case headings. Bold only for a real label.
- Do not mention AI tools inside sections (the title page has one general note).
