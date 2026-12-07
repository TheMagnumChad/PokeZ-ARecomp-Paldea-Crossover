# WJ r28 notes (2026-12-05, static only)

## Final habitat default: wj-habitat-time-09 (WJ_habitat_time09.py; build + check ok)
- Owner's final rules: no habitat for any Paradox Pokémon (SV parity, SV's 20 + customs 881-883), and SV's own
  rarity line on Mosslax and Decorator Smeargle.
- time-09 = CT stage projection-03avnsn + rarity line. It is byte-equal to wj-habitat-time-08-rare.
- Paradox check: 23 paradox species. Rows per region: Paldea 0, Kitakami 0, Blueberry 0. Lines: 0 in all 11 languages.
  The distribution equals 03avnsn.
- Rarity line: SV bunpu comment BUNPU_COMMENT_B_040_000_01, read per language from the player's copy, as a second line.
  - English: "Near Timeless Woods, Kitakami Wilds\nVery rarely seen."
  - SV gives Smeargle itself "Rarely seen.".
- Kept, not shipped:
  - wj-habitat-time-08-paradox-rare / -paradox / -plain;
  - CT stages 03avnsp (all paradoxes on the crater) and 03avnsx (customs only).
- Install gap: only wj-habitat-time-04 has an install step in WJ_steps_overlay.json. time-05..09 are private proof
  layers. The lead decides whether to step time-09.
- WJ_run_forms83.py now mounts time-09 (backup temp/wj/WJ_run_forms83.r27bak.py).
- wj-forms-02 purpose: the 13010 PLUS capture expects Kitakami pins on the Timeless Woods cells and the two lines above.
  Lint OK; static check passed (host waits for mh-83). Not queued.
- The forms text layer stays wj-forms-text-B-06. Paradox entries are marked approved in temp/wj/paradox-entries.md and
  forms-B-review.md (English final; translations still need the native-speaker check). Backups: *.r27bak.md.

## 4. Re-check against temp/xt/note-wj-custom-habitats.md
- Mosslax: subarea_su01forest polygon (705 points). This gives 19 Kitakami cells. r27's Voronoi rule gave 21 cells
  (4 extra, 2 missing), so r28 uses the polygon. Line: "Near Timeless Woods, Kitakami Wilds".
- Decorator Smeargle: Smeargle's own records, Blueberry only. This matches the note.
- Paradox pools in Area Zero: moot. The final rule shows no paradox habitat.

## 1. Edition text: what the port does today (facts for the owner)
- Z-A has one entry bank, zukan_comment_A. W17_dex.py fills every SV species from one SV bank.
  - The bank follows the player's configured SV copy (W17_edition): Violet uses zukan_comment_B, Scarlet uses
    zukan_comment_A.
  - Outputs are kept apart per edition (overlay/ vs overlay-scarlet/).
- So a Violet owner sees only the Violet line, and a Scarlet owner only the Scarlet line. This holds for SV's own
  paradoxes, every other two-line species, and the customs 881-883 (B-06 has both lines; it ships the owner's edition).
  Z-A's own species keep Z-A's text.
- Both lines on one page: Z-A has one comment label per (species, form) page and no second-entry UI.
  - The box is 3 lines (French 4); two SV entries are 6 lines. Whether the box scrolls or clips was not tested.
  - Options:
    - (a) keep the edition line (today);
    - (b) join both entries in the one label: needs a box test, and likely clips;
    - (c) a second page per species via the form list: needs form-count and model work for about 400 species. Not advised.
- This follows the owner's rule "names follow the player's edition". It is a text choice, not a spawn or content lock:
  both owners get every species.

## 5. Unchecked items, answered from code
- **Region map.** CT_habitat.c re-keys the habitat lookup as species + 2048 x (current regional dex view).
  - So the habitat page shows the region of the dex being browsed (w17_view: Paldea / Kitakami / Blueberry). It never
    switches region by itself.
  - Mosslax's rows show when browsing the Kitakami dex (Snorlax is listed there). Decorator's show in Blueberry.
  - In another view a one-region form has no rows there, which is the same as SV's stock behaviour for any species
    outside that region.
- **Unseen base form.** WJ_form_count.c only raises the entry page's form-list count (UI callers only). It never
  touches seen/caught state or the grid.
  - The grid shows "?" for an unseen species, and A on "?" opens nothing (wj-dex-02).
  - The save keeps one seen bit per form (u32). So catching only Mosslax sets Snorlax's seen word to 0b10 (nonzero),
    with form 0 unset.
  - Whether the stock grid treats "any form bit" as seen, and which page then opens, was not proven statically. The
    stock code was not traced, and no run has used a form-1-only seed.
  - Proof: a twin seed with {143: 0b10} plus one capture at the Snorlax cell. Not built; this needs the lead's go-ahead
    for a run.
