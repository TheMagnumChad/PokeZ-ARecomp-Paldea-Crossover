# WJ round 19 (2026-12-04, static; progress D:/Games/Paldea/temp/progress-WJ19.txt)

## 1. wj-gifts-05 rebuild check
`{"ok": true, "gift_rows": 8, "trade_rows": 33, "pokemon_data_rows": 41, "text_missing": 0}`

## 2. Pokédex on za-mh-75 (build run xp2-build, VX_host_alias BUILD_RUNS)
- **Works with data layers + the host's own modules** (receipt module_switches):
  - w17-dex views module (`LARECOMP_W17_DEX_VIEWS` + unlock): Paldea 400, Kitakami 200, Blueberry 243, National 845 (wj-dex-03 on mh-69 logged it installed);
  - entries / forms text (W17 + w12-03c-dex-01);
  - the 36 03-c forms (native form counts cover them, r9);
  - habitat lines (ct-habitat, `LARECOMP_W17_HABITAT`; WJ_run does not set it, so the page is not in this proof).
- **Needs a later host label:**
  - title subheading art and crowns: wj-dex-fix, mh-76+;
  - Mosslax / Decorator Smeargle / Mega Flygon / Mega Delibird on their pages: WJ_form_count, in no manifest;
  - milestone flags: WJ_dex_milestones, in no manifest.
- **Proof:** `WJ_wj-dex-08.json` and `WJ_wj-dex-08-spec.json`, not queued. Seed `wj-dex-seen-03` = -02 plus Pikachu and Sprigatito (`WJ_seed.py`).
  - Lint OK, `WJ_run.py check` passed (16 captures, stop 12710, host sha 6a3321e2…), refgate OK.
  - Frames:
    - 6050 menu, 6600 title (stock art), 6950 Paldea grid;
    - Sprigatito No.001 (port): 7400 entry, 7750 MINUS, 8050 grid;
    - Wooper No.053: 9100 entry, 9400 Paldean Form (new form), 9700;
    - Pikachu No.074 (stock): 10580, 10900;
    - views: 11450 Lumiose, 11750 Kitakami, 12050 Blueberry, 12350 Hyperspace, 12650 National.

## 3. Edition check of dex data: answer `D:/Games/Paldea/temp/vt/requests/pokedex-R_pokedex_order-repin-answer.md`
- Order is the same in both editions. Entry text follows the edition in W17.
- The checked species all carry Violet's _B text in w12-03c-dex-01, including the box legends Koraidon (dev 998) and Miraidon (dev 999).
- Pins:
  - the W12 store hash in WJ_dex_order;
  - the non-edition names w17-dex-order-01 and w12-03c-dex-01, mounted by WJ_overlay;
  - R_pokedex_order's VIOLET dump, which has no consumer.
- Unapplied patch: `D:/Games/Paldea/temp/wj/dex-edition-r19.patch`, 4 files.

## 4. `D:/Games/Paldea/temp/wj/side-content.tsv`
12 activities. Only the Ogre Oustin' row is checked against SV script; the rest come from game knowledge.
