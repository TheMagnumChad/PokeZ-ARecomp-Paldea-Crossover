# WJ round 18 (2026-12-04, static; progress D:/Games/Paldea/temp/progress-WJ18.txt)

## 1. Edition names: `WJ_edition_text.py` → `wj-habitat-time-04` (check OK)
- **Cause:** SV stores edition text as label pairs: `<base>_A` is Scarlet, `<base>_B` is Violet. The bare base label holds a runtime `[VAR]` tag.
  - CT's habitat builder (`CT_dex_distribution.py`) keeps both academy map markers, so the nearest-marker pick wrote "Naranja Academy" into Violet lines.
  - Rule for CT: drop markers whose label ends in the other edition's suffix.
- **Fix:** every `_A`/`_B` pair in SV's own `place_name`, `ymap_place_name`, `trname` and `monsname` (3 pairs: the academy ×2 and AI Sada/Turo). In every language, the other edition's text becomes the player's edition's (edition from `W17_edition`).
  - Changed: 2 lines × 11 languages (Garchomp 445 and my Magnezone 462 copy).
- **Sweep:** `WJ_edition_text.py sweep`, plus a literal check for Koraidon/Miraidon/Sada/Turo in every language. Nothing else in `wj-habitat-time-03/04` or `w17-dex-order-01`.
- **Doc pages:** `obtainability.md` calls no species version-exclusive.
  - The legend gift row keeps `edition_eligible`: it is the edition's own story legend, not a spawn.

## 2. Open gift items (`WJ_gifts05.py` → `wj-gifts-05`)
- **Munchlax:**
  - SV's `main.blua` ties `s1_main_0160_oniballoon_gonbe` to `ONIBALLOON_REWARD_03` and `oniballoon_entrynpc_*`.
  - `su1_world_npc` places the entry NPC `shrine_shop_npc_tr1310_scaryf_NoA1_1` (tr1310_scaryf, popup `popup_s1_oniballoon_entrynpc_01`) at (1404.9, 210.3, -863.7) → p1_dlc1, pack `tr1310_scaryf-tr1310_00`.
  - Gate: the `_REQ` flag. Its writer is the Ogre Oustin' first clear; the minigame is not ported.
- **Starter:**
  - The default build's ek5 already hands it out: Clavell's W25C menu → command 10 `pld_ek_start_<choice>` (MAPNAME_LUMIOSE), and it writes `WEVT_COMMON_0080_FIRST_POKEMON` = 0/1/2.
  - **Leave it.** My three starter rows are dropped.
  - Only values differ: ek5 copies the stock donor (talentVNum 3, talentScale -1, never shiny), while Compass says talentVNum 2.
  - SV rareType 0 → normal odds is my mapping and is unverified; SV's starters behave shiny-locked in play. Keep ek5's never-shiny. Details: `rows.json` `ek5_starter_diff` (ek5 owner).
- **Eggs:**
  - Stock `pokemon_data` has no egg field: the fields are id, devNo, levels, sex, form, rare, tokusei, seikaku, talent×3, waza, holdItem, oyabun×2, condition.
  - None of the 32 stock gift rows is an egg; Z-A has no eggs.
  - The egg work (JP hj3-egg) must add: an egg party record (egg bit, hatch counter, egg met data, nickname "Egg"), the hatch step, and the giver hand-off.
  - Until then, data gives a hatched Lv1.

## 3. Trades (same stage + `wj-trades-text-01`)
- **Text from SV's own `script/field_trade`** (239 lines, 11 languages; 0 missing):
  - nickname and OT name labels appended to Z-A's own nickname bank `common/namelist`, where stock keeps `trade_a_nickname_NN` and its `sub_NNN` OT names: `pld_trade_nick_<key>`, `pld_trade_ot_<key>`;
  - the dialogue as bank `wjtr`.
  - SV spells one guest `siano`.
- **command 10:** `[row, trader npc, SV trainerId, pld_trade_nick_<key>, NONE, MALE|FEMALE]` (SV parentSex 1/2), stock's shape.
  - Open: stock takes the OT name from the OT NPC; how the NPC carries its name label (LF method) is unchecked.
  - Open: the `wjtr` bank needs a TextResource per area (DT does this per area).
- **Held item:** SV 50 = Z-A 50 = Rare Candy → holdItem 50.
- **Three rows added, `needs_forms_set: w12-sv-pokemon-03-c`:** 917-1 Dudunsparce three-segment, 194-1 Paldean Wooper, 128-1 Paldean Tauros.
  - The sealed 03-c candidate has all three complete: personal, dex, catalogue, icons and model folders. Dudunsparce needs nothing beyond 03-c.

## 4. `.pc-work/WJ_steps_overlay.json`
- 10 add_steps in XW's format, all depends on known ids, and every script exists:
  - dex order, flags, rewards, Jacq, title, habitat, habitat-extra, edition-text, gifts/trades;
  - host modules: reference only.
- `needs_upstream` lists the steps with no W21 id yet: ct-habitat, xt-wild, xt-city, xb15-staff, dt-givers.
- `reference_only_pieces` lists QA/trace layers and superseded stages.
- Edition comes from `W17_edition` (W21 step env is not placeholder-expanded).

## 5. Blank form entries: `WJ_forms_text.py`
- `wj-forms-text-A-01`: base form's line, 11 languages, 10 labels each.
- `wj-forms-text-B-01`: English only, wrapped ≤ 54 characters, typographic apostrophe.
- Per-form mix: `WJ_forms_text.py mix 58:A,59:B,…`.
- **Translating B:** 10 entries × 10 languages = 100 lines. It needs a translator per language who respects Z-A's line width (CJK wraps by characters), plus a review against each language's Pokémon terminology. Machine translation alone is not native quality.
