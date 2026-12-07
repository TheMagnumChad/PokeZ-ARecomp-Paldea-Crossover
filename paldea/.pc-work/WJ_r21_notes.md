# WJ round 21 (2026-12-04, static; progress D:/Games/Paldea/temp/progress-WJ21.txt)
- XW fix list (13): all closed. Re-ran XW_overlay_merge with OUT=D:/Games/Paldea/temp/wj/xw-recheck (the helper's own report untouched): WJ 0 issues, 0 cycles, 0 collisions.
- New WJ_player_steps.py (XN_player_steps pattern): runs the unchanged WJ builders with the private root keyed to {private}/{ws}
  (WJ layers always; other inputs when their step wrote a keyed copy) + dev-stage aliases for a player copy
  (w13 fixed-gifts-02-{profile}, w19 {profile}/items-07, XT xt-wild-paldea-04 / xt-town-o-06k2, CT {edition} seal). Fixture: no change.
  All 9 step checks pass through it on the fixture; the alias mapping is unit-checked only (no player copy staged here).
- WJ_steps_overlay.json (backup temp/wj/WJ_steps_overlay.r20bak.json): build/check via the wrapper with --profile {profile};
  outputs {ws}<layer>; replaces_layers per step (produced + superseded intermediates); chain fixed from real reads
  (flags reads rewards-02, so rewards now precedes flags; flags builds wj-gifts-01 too); habitat inputs = XT step outputs;
  needs_upstream: ct-habitat, xr-item-balls (new), xb15-staff, dt-givers. Sets: order/flags/rewards Set 3; habitat, habitat-extra,
  edition-text, gifts-trades, jacq Set 4 (edition-text pulled to Set 4: time-04 is the bank to mount); title + host modules rest.
- Event script: no WJ layer ships or edits event_ik.blua (find over wj-*/w17-dex-* layers: no .blua). Gifts/trades/Jacq/proof = trigger/talk rows,
  pokemon_data, text: data. Nothing to convert.
- Open: xt-wild-paldea-04 / xt-town-o-06k2 not staged here, so habitat coverage on them is untested; w19 items-07 holding BI_item_map.json is assumed.
