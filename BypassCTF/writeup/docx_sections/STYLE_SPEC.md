# Section spec for Buff_Jesus_BypassCTF_Stage1.docx

One markdown file per challenge, in this folder, with the exact filename you were given.
A script turns these into the final DOCX, so stick to the format below.

## File format

```
# <Challenge name as on the board>
category: <Cryptography | Forensics | Steganography | Hardware | Reverse Engineering | Miscellaneous | OSINT | Web | Pwn | Sanity>
points: <number, or blank if unknown>
author: <challenge author, or blank>
file: <handout file name(s), comma separated, or none>
flag: BYPASS_CTF{...}

## Description
<the challenge description, copied verbatim from the challenge's .txt file
(format of that file: name / points / author / blank line / description).
If no description file exists, write one plain sentence saying what was handed out.>

## Solution
<body, see rules>
```

## Markdown the builder understands

- `### Heading` for each step (sentence case, e.g. `### 1. Rebuild the stripes`)
- plain paragraphs separated by a blank line
- `- item` bullets and `1. item` numbered lists
- fenced code blocks with ``` (keep each under ~15 lines)
- `inline code` and **bold** inside a line (bold sparingly)
- simple pipe tables (`| a | b |` with a `|---|---|` row) for stage lists
Nothing else: no images, no nested lists, no HTML, no `####`.

## How the solution is laid out (official BypassCTF write-up format)

1. `### Overview`: one short paragraph. What the handout is, what the trick is.
2. `### 1. ...`, `### 2. ...`: the steps someone new follows to get the flag. Each step is a
   few sentences plus, where it helps, the one decisive snippet (the key computation, command
   or parameter), not a whole solver. Name the solver script from our repo if one exists.
3. A formula or rule gets its own `###` heading, then the formula, then one line on why.
4. Optional `### Traps`: bullets for things that cost us time (decoys, wrong generator, off-by-one).
5. Long chained challenges (20 stages etc.): one table of stages (stage, what it is, how solved)
   instead of a heading per stage.
6. Do not repeat the flag in the body; the builder prints it under "Flag".

Target length: 200 to 600 words of prose per challenge. Huge ones may go to ~900 with a table.

## Writing rules (strict)

- Plain and direct. No themed storytelling, no "our heroes", no game lore beyond one line.
- State rules and facts as given. If a step was done live and can't be shown, say so in one line.
- Only facts from our write-ups, solvers and handout files. Never invent values, offsets or keys.
- No em dashes or en dashes. Use periods or commas. Straight quotes only. No emojis.
- No AI words: crucial, delve, leverage, utilize, robust, seamless, pivotal, showcase,
  underscore, intricate, landscape, tapestry, testament, additionally, furthermore, notably.
- No "not just X, but Y", no forced groups of three, no "serves as", no filler
  ("it is important to note", "in order to"), no closing summary lines.
- Active voice, past or present tense, "we" for the team. Whole sentences with articles.
- Sentence case headings. Bold only for a real label, never "**Thing:** Thing is...".

## Example (short)

```
# The Breath We Lost
category: Steganography
points: 500
author: ...
file: The_Breath_We_Lost.zip
flag: BYPASS_CTF{endure_and_survive}

## Description
...verbatim...

## Solution
### Overview
The zip holds four chest X-ray PNGs and a line of three-letter words. Each plate's lowest
bit plane is noise on its own. XOR the four planes together and a word list appears that
decodes the transmission.

### 1. XOR the LSB planes
Each LSB plane alone is about 50% ones. The XOR of all four is about 3.5% ones and shows a
text panel mapping three-letter words to characters.

` ` `
xor = (a[0]&1) ^ (a[1]&1) ^ (a[2]&1) ^ (a[3]&1)
` ` `

### 2. Decode the transmission
Translate word by word. Case matters: lowercase words map to a..z, a second set maps to
capitals, and `rut`, `den`, `lid` are `_`, `{`, `}`.

### Traps
- A single plate shows nothing. The lexicon only appears after XOR-ing all four.
```
(` ` ` above stands for a real triple backtick.)
