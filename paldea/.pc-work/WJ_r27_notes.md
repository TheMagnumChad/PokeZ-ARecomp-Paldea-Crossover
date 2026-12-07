# WJ r27 notes (2026-12-05, static only)

## 1-2. Mosslax typography and "a sort of": wj-forms-text-B-05
- English: "It's" → "It’s". Stock Z-A English has 139 ’ and 0 straight apostrophes. It uses "..." (once) and never "…",
  so the three dots stay.
- JPN: 一種の restored, 4 lines. KO: 일종의 restored, 4 lines ("동면 중에" for "while hibernating").
- Sources: WJ_forms_text_b5.py and WJ_forms_text_mosslax_i18n_05.json. B-04's json is unchanged and still checks.

## Owner additions: wj-forms-text-B-06 (WJ_forms_text_b6.py, WJ_forms_text_r27_i18n.json; 44 files; the step ships it)
- **Decorator Smeargle (235_001):** owner text verbatim, plus 10 translations.
  - Before: W18's English line "A Smeargle with a rare flair for decoration. …", unwrapped, in every language.
- **Paradox 881/882/883 (_000):** WJ entries in SV's Past Paradox pattern, in the player's edition voice (A Scarlet /
  B Violet). On the Violet fixture the B text ships.
  - Before: W18's English lines, unwrapped, in every language.
  - Owner review copy: temp/wj/paradox-entries.md (pattern, each entry beside the SV entries it is modelled on, fit).
- **Category ZKN_TYPE_881-883:** SV's own Paradox category per language (Great Tusk's zkn_type), equal to Z-A's
  ZKN_TYPE_797-799. Before: "Paradox Pokemon", without the accent.
- Review file: temp/wj/forms-B-review.md (r26 copy: forms-B-review.r26bak.md). Every new line is in it;
  owner-text translations are marked. ⚠ marks 19 lines.
- Every new entry fits: 3 lines (Paradox French B: 4, within French's stock limit of 4). Decorator: 1-2 lines.

## 3. Custom habitats: wj-habitat-time-07 (check ok, 23 files)
- `WJ_ct_custom.py stage compass` builds the CT twin `…projection-03avnsc-seal-01` (03avns + the five).
- `WJ_habitat_time07.py` builds time-07 (time-06 + the lines below).
- Finding: SV has **no habitat records for any Paradox Pokémon** (stock and Compass; e.g. Great Tusk 0 records), so SV
  shows no habitat map for them. The three customs instead get SV's own Area Zero marker,
  ymap_mission_place_name_a_w23 "The Great Crater of Paldea", on the 9 Paldea cells nearest it (CT's place rule).
- The five lines:

  | Species | Line | Region page |
  |---|---|---|
  | 881 / 882 / 883 | "Near The Great Crater of Paldea" | Paldea |
  | Mosslax (143_001) | "Near Timeless Woods" (the 21 Kitakami cells with spawns whose nearest marker is Timeless Woods) | Kitakami |
  | Decorator Smeargle (235_001) | Smeargle's records copied as form 1: "Near Savanna Biome, Savanna Plaza" | Blueberry (SV has Smeargle only there) |

- The spawn helper's note (temp/xt/note-wj-custom-habitats.md) was not there yet. The rows follow the owner rules
  directly, and will be re-checked against that note when it lands.
- Presentation:
  - A form's habitat is its own record. SV keys habitat by (species, form), e.g. Paldean Wooper's line differs from
    Wooper's; Hisuian Voltorb has "Near Tagtree Thicket…".
  - So Snorlax's page keeps Snorlax's places (Kitakami: "Near Timeless Woods", 1 cell). Mosslax's page shows its own
    21 Timeless Woods cells, Kitakami only.
  - A rare replacement shows the same places as its species (Decorator = Smeargle's cells). SV marks rarity only in its
    comment line (e.g. Pikachu's "Rarely seen."). Adding SV's own "Rarely seen." line to Mosslax and Decorator would
    match SV style. Not built; the owner decides.
  - Not checked: which region map the habitat page opens on for a form whose records are in one region only.

## 4. mh-83 carries the habitat and dex-view modules
- MH_mh83_gameplay.py composes `M.modules_for('mh-76')` + mh-81's + mh-84's + its own.
- modules_for('mh-76') = 64 modules, including w17-dex (dex views), ct-habitat and wj-dex-fix. modules_for('mh-75') has
  w17-dex and ct-habitat.
- So za-mh-83 (build run gpx-build) is the right host for wj-forms-02.
- wj-forms-02 now uses habitat time-07 and adds PLUS (Mosslax habitat) at 13010; stop 13070. Lint OK; static passed.
  Backups: temp/wj/*.r26bak*.

## 5. Which page opens first: the normal form (form 0)
- The stock save that these seeds come from (lumiose-open-01) has Mewtwo forms 0-2 caught, and the record's byte 0x5A is 1.
- Yet wj-dex-02 frame 10370 opened Mewtwo on its normal page (Psychic, 6'7"/269 lbs), with the MINUS form icon shown.
- So an entry opens on form 0 when form 0 is seen, and MINUS steps to the forms. This matches wj-forms-01's plan:
  9790 normal Voltorb, 10220 Hisuian.
- Not checked: a species whose form 0 is unseen.

## Queued-run note
- wj-forms-01 (queued) is unchanged as a spec. Its runner now mounts the rebuilt wj-forms-text-02 (B-06, 44 files: the
  zkn_type banks are new). The Hisuian Voltorb text is unchanged. Static check passed.
