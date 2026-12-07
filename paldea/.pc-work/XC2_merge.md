# XC2 · Pokémon Center healing + Mart menus in place (all 34 Centers)

Static only; nothing here has run natively. No host code (stock `SBB474E73F41926D0` recovery and `S3ABCFEF1B4CD2D99` buy are called from the Lua event), so no `MHnn_merge` block and no label request.

## What it is
- Layer `D:/Games/Paldea/pc-agent-20261114/private/xc2-centers-01` (`XC2_centers.py stage|check`, sealed, manifest has per-file SHA-256 + an invariant report). It is the **release composition** (CH stage `compass-04-gated` + QY `services-03` + TS `center-fixture-compass-03`, run through `ts.apply`, `qy.mount_contacts`, `qy.mount_events`, `ts.verify_stock`) written out on one scratch tree, area-renamed p1_wrld → p1_wrlv like IT_wrlv. Inputs are the generator outputs from the user's own SV copy (retained Violet 4.0.0 + Compass), private on D:.
- Report: 31 field + 3 Mesagoza Centers, 34 nurse/clerk pairs, 140 direct counter contacts (kind-4 points, 2 per role), Mart line-up by badges 0..8 = 8/12/12/17/18/19/22/23/24 free items (42 SKUs total incl. Tera Shards behind `FEVT_TAKARA_CHANGE_TUTORIAL_CLEAR`). 77 files / 11.9 MB: groups `main` (75: placements, transform, talk, trigger_map_t2, event_ik, shop + lineup, ik_message hc01, CH scenes, the p1_wrlv and p1_msc1 `ce_doors` leaves with doors filtered and points added), `w7` (system_flag with the badge flags), `w19` (item_data with the ported SV items).
- Not in the layer: the area-root links (appended to the one mounted p1_wrlv root: CH services + CE leaf; `XC2_run.patched_root`), and the 44 stub-room scene files QY deletes (an overlay cannot remove files; they are unreferenced once the doors are gone).

## Tests
`python -B XC2_specs.py` writes `D:/Games/Paldea/temp/xc2/*` and `D:/Games/Paldea/temp/xc2-specs.txt`. Runner `XC2_run.py <plan>` (mount on the W4 p1_wrlv world like CH_services.mount, `run_unified_za_qa` LAYERS key `xc2_ingredient`; `<plan> check` is the static gate). Per town one heal run (lead starts at half HP; saved lead must be at max HP) and one buy run (exactly one item +1 and a money debit in the authenticated save); each ends with the player walking away. Los Platos East (PC_02, nearest to the opening) and Cortondo East (PC_07). Mesagoza East: the existing `TS_ts-mesa-*` specs (city world needs the GQ/DY mount; not re-run through this layer).
Line-up for the reviewer: `D:/Games/Paldea/temp/xc2/xc2-expected-mart.json` (per badge count, CH's own rows). **Prices:** the Mart shows Z-A `item_data` prices; the SV prices (`sv_price`) apply only once the `shop-price` host module exists (HM_shops2.md). Only ported SV items carry SV price (via the w19 group).

## Promotion / merge notes
- The layer ships whole copies of event_ik, placement, transform, shop_item, shop_item_lineup, trigger_map_t2, trigger_global; W21 already merges these per stage (`W21_TS_CENTERS=1`, `W21_tables.merge_tables`, `QY mount_events`). Do NOT mount `main` beside ek5/w6t in the shared build as is: event_ik, placement and transform would shadow ek5's (same logical paths, different bytes; probe: ek5 7,668,297 B event_ik without the CH branch). Use it as a test stage or feed the same inputs through W21.
- Shared build today has no W19 item_data and its lineup is w12's; groups w7/w19 exist so a build that has them can mount `main` only. The shared build's `ek5` flag table already has all 9 gate flags.
- Verified static facts: all inputs digest-pinned (CH c8e9495d, QY ae3fb8d8, TS bf462ef1), W4 p1_wrlv roots accept both links, no overlap with W4's 161,390 overlay files, longest mounted path 253 chars (< 260).

## Unverified (most important first)
1. Kind-4 contact firing from a `p1_wrlv` point, arrival 0.4 u inside the box, with no facing (HM_shops2.md list items 1-4 still open).
2. Whether kind-1 NPC rows in `trigger_global` (CH) vs the W6T tf21 talk tables decide the NPC route; the contacts are the primary path in these specs.
3. Menu input timing (X/R/A save, A/A/A + B/B at the Mart) copied from TS_qa, never run; the first run will show if the Mart opens with A,A,A buying exactly one.
4. Prices shown are Z-A's; tier-0 line-up is 8 items (ids in the expected-mart file).
