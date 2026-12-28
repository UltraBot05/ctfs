# Echoes of the Old World — OSINT (250)

**STATUS: SOLVED ✅ — flag accepted.**

## Answer
Narrator's shop is now **BUTIK JOHN & MARY** (Polish leather-goods boutique), **ul. Oleandrów 5,
Warszawa**.

**FLAG (confirmed):** `BYPASS_CTF{John_&_Mary}`
→ store's **display casing** (title case), spaces → `_`, "&" kept. NOT lowercased — the
`store.lower()` transform from the sibling challenge did NOT apply here.

**REJECTED earlier:** `MOYA MATCHA` (Oleandrów 6) — wrong; it's on the EVEN side, across the street
from the jeweler, so it can't "share a neighbour" with it.

## Solve path
1. `chall/Echoes of the Old World/somewhere.png` — Warsaw street scene: advertising column (słup)
   with Polish antiques ads, a **"JUBILER"** storefront (warm-lit, diamond-lattice grille upper
   windows, blue base), two QR codes. Car plate starts "W" = Warsaw.
2. Small QR (OpenCV `detectAndDecodeCurved`, warped on the cylinder) → `845145127.com/...`.
   `845145127 = 503 × 509 × 3301` → points at **Cicada 3301**'s own 2012 domain → dates the photo
   ~Jan 2012 (so 2011 Street View is the right "before"). The numbers aren't needed for the answer;
   the big grey block is a decoy.
3. Reverse image search → Cicada 3301 poster motif (QR on ad column) → 2012 Cicada posters were on
   columns in several cities incl. **Warsaw** → documented Warsaw location **Oleandrów** (≈ no. 6).
4. On Oleandrów the "JUBILER" = **Silver-Lech. Rojewski P. / Rojewscy Biżuteria**, jeweler at
   **Oleandrów 5** (confirmed: 2011 Street View shows the same blue diamond-lattice shutters reading
   "JUBILER / S" — matches the photo). Stable landmark, present since ≥2011.

## Storefront order, south side (EAST = Marszałkowska → WEST = Skwer / no. 7)
`switcha · Hello Piercing` — `[building entrance: wooden double doors]` — **JEWELER (Silver-Lech)** —
**Sen Nocy Letniej** (orange "S" panoptikum; immediate west, confirmed by clicking its Street-View
POI) — **JOHN & MARY** (last unit of no. 5, before no. 7) — `[no. 7 residential]`.

## Riddle → unit
"We never shared a wall, though we shared a neighbour" (narrator ↔ jeweler):
- Jeweler → **Sen Nocy Letniej** (the shared neighbour, shares a wall with the jeweler) →
  **JOHN & MARY** (narrator's shop: 2 doors west, shares neighbour Sen Nocy Letniej, no shared wall).
- Matches the story: a retail shop with "keys beneath the counter" (JOHN & MARY = leather-goods
  boutique with a counter). The unit's window frame went blue (old shop) → yellow (refit) = tenant
  change = "a different name now hangs where mine once stood."

## Evidence for JOHN & MARY = the west unit
- Google Maps: JOHN & MARY, **Oleandrów 5**, plus code **6289+M8** (jeweler is 6289+M9); ~10 m along
  the façade from the jeweler pin = ~2 shop widths, ~4 m from the no. 5/no. 7 boundary → last unit.
- Website **johnandmary.pl**: "BUTIK JOHN & MARY, ul. Oleandrów 5, 00-629 Warszawa"; brand written
  **"JOHN & MARY"** (uppercase + ampersand); hours Tu–Fri 14:00–19:00, Sat 12:00–16:00 → explains the
  grille-down morning Street View capture (not vacant).

## Notes / dead ends
- IGEN vintage (Oleandrów 5, temp. closed) — its map label is offset LEFT of its pin; by longitude it
  sits EAST of JOHN & MARY, not the west unit. Not it.
- Stretch me Warsaw — map places it inside no. 7. Not it.
- The two jeweler listings (Silver-Lech / Rojewscy Biżuteria) are one physical shop.
