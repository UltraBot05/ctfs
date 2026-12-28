# What Silence Conceals (OSINT/stego, 100) — SOLUTION

## Stage 1 — steghide
- Poem acrostic of first 8 lines = **STEGHIDE**; highlighted word **SURVIVE** = passphrase.
- `steghide extract -sf unknown_img.jpeg -p SURVIVE` -> 130-byte message:
  > Name the person who captured the image, the year and the country (abbreviation)
  > BYPASS_CTF{Name_Year_Country}

## Stage 2 — OSINT (reverse image search) — PHOTOGRAPHER NOT YET FOUND
- Object: **Head of a Guardian**, Brooklyn Museum, accession 86.21, 13th c. Kamakura, Japan.
  Country = US (Brooklyn Museum, New York). CONFIRMED.
- Challenge photo fingerprint (must match ALL): 3/4 view head turned RIGHT; square white
  plinth with CORNER toward camera; a SECOND white plinth at right; bright white framed
  panels upper-left; two light spots upper-RIGHT; crown near top edge.

### Ruled out (same object, NOT the exact frame)
- cloudfront mobile-upload (round plinth, white room)
- Joe Mabel, Wikimedia Commons -01 (left profile) & -02 (tight frontal), taken 8 Oct 2025
- edenpictures "Fierce Head" Flickr (round plinth, 2018)
- nefad_p7 Threads post DclqSLfltY6 (FRONTAL, crown fully visible, doorway left) — NOT it
- `JoeMabel_2025_USA` (prior attempt) = wrong

### Still to check (Google Lens "Visual matches" named posts)
- Flickr "Head of a Buddhist guardian | View on Instagram instagr.am/p…"
- Flickr "Brooklyn Museum | Head of a Guardian Before entering most Ja…"
- Reddit "Head of a Heavenly King with crystal eyes…"
- Instagram "The Brooklyn Museum #brooklyn #artphotography…"
- Facebook "#brooklynmuseum #sadikchauha", YouTube video, Flickr "pockethsu"

Flag format: BYPASS_CTF{Name_Year_Country} (country abbrev US/USA).

### Teammate handoff (What_Silence_Conceals_Handoff.zip) — synthesis
- Strong lead: carrier is likely a **Google Maps contributed photo** of the Brooklyn Museum
  (no EXIF, 243x304 crop, review-gallery origin). Pursue Maps photos of the guardian head.
- FAILED guesses (do NOT resubmit): **Phoenix Ashcroft** (May 2025, frontal, neck cropped),
  **Rody Sakr** (round cylinder plinth; "Dec 2019"/"Mar 2018"). Both are Maps contributors.
- Also checked, no match: Woo Young Kim, Brian Chastain, John (Maps reviewers).
- Country US or USA both open (note doesn't say 2- or 3-letter). Year = capture vs upload unresolved.
- Match criteria: rectangular plinth + visible wooden base + clipped crown + 3/4 (figure's right).
- Teammate's fallback: ask organizer one hint (map listing vs photo site; capture vs upload year).
