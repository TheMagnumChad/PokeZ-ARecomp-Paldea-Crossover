# WJ r26 notes (2026-12-04/05, static only)

## Owner question: do forms share a dex page and number with their species?
- Yes. A form has the same National number and the same single grid cell as its species. It is a page inside that
  species' entry, switched with MINUS.
- Frames:
  - wj-dex-02 frame 10050: one cell per species (No.150 Mewtwo; Megas are not separate cells; the Mega Dex is its own R tab).
  - wj-dex-02 frame 10370: Mewtwo's entry with the form icon (MINUS) beside the type icons.
- No form page has been captured yet; wj-forms-01 captures one.
- This is stock Z-A behaviour. Stock Z-A zukan_comment_A has 229 form-specific rows `ZKN_COMMENT_A_<species>_<form>`,
  for example Alolan Raichu 026_001, Alolan/Galarian Meowth 052_001/002, the Floette colours 670_001-006 and the
  Pumpkaboo sizes 710_001-003.
- Each form page has:
  - its own text (that label);
  - its own type, height and weight (Z-A personal data per form);
  - its own model;
  - its own habitat line (`msg_ui_pokedex_sp_ct_<world>_<slot>_<form>`; e.g. Hisuian Voltorb "Near Tagtree Thicket,
    Caph Squad’s Base" vs Voltorb "Near East Province (Area Three)…").
- What the port added:
  - the 36 03-c form data and text (w12-03c-dex-01);
  - the form-count hook (WJ_form_count.c, LARECOMP_WJ_FORM_COUNT, host mh-83), so the custom forms (Mosslax, Decorator
    Smeargle, Mega Flygon, Mega Delibird) get a page;
  - the B text for the ten forms.

## 1. Install step: B is the default
- `WJ_player_steps.py [--profile P] wj-forms-text build|check [--forms A]` runs `WJ_forms_step.py` →
  {ws}wj-forms-text-02. Added to WJ_player_steps STEPS/OWN and to WJ_steps_overlay.json add_steps
  (backups: temp/wj/*.r25bak*).
- Default choice is B; `--forms A` builds A.
- check covers three things:
  - rebuild equals the manifest;
  - the files on disk are unchanged;
  - on the fixture, every byte equals private/wj-forms-text-B-04. Measured: ok, and A gives A-01, also ok.
- **Fix found:** B-02's Korean Rockruff line named the species "암편"; the game's Korean name is "암멍이".
  - B-03 is B-02 with that fix (WJ_forms_text_b3.py, WJ_forms_text_B_i18n_03.json).
  - B-04 is B-03 plus Mosslax.
  - The step ships B-04. B-02 is unchanged and still checks.
- Every other species name in all languages matches SV's monsname. The Hisuian lines don't name the species.

## 2. Proof runs
- `WJ_wj-forms-01-spec.json`:
  - setup: za-mh-75, WJ_run_forms.py, seed wj-dex-seen-05 (Voltorb forms 0-1), forms bank wj-forms-text-02 (B-04),
    habitat time-06. Lint OK; static check passed.
  - route: National grid, then 7 DOWN (3×1 + 4×2 rows), then 3 RIGHT.
  - captures: 9360 grid cell No.100; 9790 entry page; 10220 after MINUS (Hisuian page with B text); 10650 habitat.
- `WJ_wj-forms-02-spec.json` (Mosslax):
  - setup: za-mh-83 (gpx-build; the first host with the form count), WJ_run_forms83.py.
  - same as forms-01, then B B, 3 DOWN, 1 UP and 1 LEFT to No.143.
  - captures: 11720 cell; 12150 Snorlax; 12580 Mosslax page.
  - Lint OK; static check passed except "host not ready: Build mh-83 first".

## 3. Review handout: D:/Games/Paldea/temp/wj/forms-B-review.md
- One section per language with the English beside each line. ⚠ marks 11 lines.
- Mosslax is marked as a translation of owner-written text.

## 4. Fit
- Z-A ships no width table in its text data; the line breaks are baked into each entry. The limits below come from
  Z-A's own entries (p99 / max visible characters per line; JPN counts ruby kanji as their base characters).

| lang | limit used | stock p99 / max | stock max lines | ten B: longest (slot) | Mosslax longest | Mosslax lines |
|---|---|---|---|---|---|---|
| English | 54 | 54 / 56 | 3 | 54 (744) | 54 | 4 |
| French | 51 | 52 / 55 | 4 | 51 (744) | 51 | 4 |
| German | 50 | 52 / 55 | 4 | 50 (744) | 50 | 4 |
| Italian | 51 | 52 / 55 | 4 | 51 (628) | 48 | 4 |
| JPN / JPN_KANJI | 18 | 21 / 23 | 3 | 16 (744) | 15 | 4 |
| Korean | 20 | 22 / 24 | 3 | 20 (549) | 20 | 4 |
| Spanish / LATAM | 50 | 51 / 52 (LATAM 50 / 53) | 4 | 50 (571) | 49 | 4 |
| Simp / Trad Chinese | 14 | 16 / 19 | 3 | 15 (571) | 14 | 4 |

- The ten B entries are within stock widths and stock line counts in every language. The Chinese 15 is a hanging
  punctuation mark, under stock's 16.

## Mosslax (owner text)
- Before: every language showed W18's English line, unwrapped. It is the 03c bank's 143_001: "It has slept in one spot
  for so long that moss and grass have rooted all over its body. It draws nutrients from the soil while it naps."
- Now: B-04, English verbatim, the "Ditto" version per the owner. Variant noted: "dittos".
- Fit: the English wraps to 4 lines (54/51/54/19). Width is fine; it needs 3 lines at a width of 61, above stock's max
  of 56. So it overflows stock English by 1 line (stock English never exceeds 3).
  - Stock French has 9 four-line entries and German 14, on the same dex page.
  - The 4th English line is expected to show, but this is unverified until wj-forms-02's frame 12580.
  - How Z-A handles longer text (scroll, smaller font) is not known statically.
- Translations stay within 4 lines (JPN and Korean were tightened, and flagged).
