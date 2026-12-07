# WJ r24 notes (2026-12-04, static only)

## time-05 + proof
- `WJ_habitat_time05.py` → private/wj-habitat-time-05 (check ok, 23 files). It is time-04's banks with Perrserker 863 and
  Sneasler 903 set to SV-Compass's own habitat text, plus the 03avn distribution table (their map rows).
  - time-03 had already given both a donor line ("Near Casseroya Lake, Montenevera"); time-05 replaces it in place.
  - Retained 02/03/04 are unchanged.
- Proof wj-dex-10 (not queued):
  - files: .pc-work/WJ_wj-dex-10-spec.json, WJ_wj-dex-10.json, runner WJ_run_hab05.py;
  - seed: wj-dex-seen-04 (WJ_seed04.py, = -03 + Sneasler);
  - checks: BF_spec_lint OK, WJ_run_hab05 static check passed.

## 1. Spawns with no dex habitat line (temp/wj/r24-spawns-without-dex.json)
- Paldea: 444 spawn keys (xt-wild-paldea-03c + xt-city-spawns-06), 0 without a line (time-03 covered them).
- Kitakami: 161 keys (w5d-…-f3 k1a/k1w), 8 without a line: Pikachu, Stantler, Seedot, Nuzleaf, Whiscash, Pachirisu,
  Orthworm, Toedscool.
- Blueberry: 239 keys, 2 without a line: Minccino, Cinccino.
- Reason for all 10: Compass removed them from SV's DLC dex grids (status 'removed' in compass-consumers) while its own
  DLC spawn tables keep 1 row each. So they spawn with no dex record. This is a Compass-internal inconsistency, not
  National-only, fixed or town.
- Data fix available if wanted: give these 10 SV's stock grid record (they have one).

## 2. SV's dex for fixed or static species
- SV's habitat comment banks (bunpu_comment_A/B, _dlc1/_dlc2) are empty for Dragonite, Spiritomb, Garchomp and
  Maushold, in stock and Compass alike. Pikachu, for comparison, gets "Likes being near trees." / "Rarely seen.".
- So SV shows only the map location, with no comment line. Ours shows the place line and no day/night line, which matches.

## 3. Forms text
- A = private/wj-forms-text-A-01 (11 languages, existing).
- B = private/wj-forms-text-B-02 (new, 11 languages):
  - English is identical to B-01;
  - 10 authored languages in WJ_forms_text_B_i18n.json (LATAM = Spanish and JPN = JPN_KANJI, as Z-A pairs them);
  - wrapped to Z-A's measured widths, every entry 2-3 lines.
- Summary for the owner: temp/wj/forms-choice.md.

## 4. Scarlet self-check
- `WJ_habitat_selfcheck.py --profile stock|compass` checks four things:
  - the source edition-only record keys;
  - the stage counts (stock 356/155/181 with blacklist 148/31/36; compass 439/156/245 with 23/0/0);
  - all 34 exclusive keys present;
  - the edition-text count.
- It passes on this Violet copy for both profiles.
- Measured: the DLC edition-only species are Gligar, Cramorant / Aipom, Morpeko (Kitakami) and Alolan Vulpix,
  Cranidos / Alolan Sandshrew, Shieldon (Blueberry). Volbeat, Illumise, Plusle and Minun have edition-split cells,
  which the all-versions stage merges.

## 5. temp/wj/reading-queued-r24.md (170wj, dex-08 and dex-09 with exact frames, plus dex-10)
