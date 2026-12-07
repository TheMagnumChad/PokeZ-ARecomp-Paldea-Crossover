# Trigger-table provider contract (trigger_map_t2.bin) — XS, 2026-12-05

Applies to every stage that adds or changes rows in `ik_event/bin/trigger/map/trigger_map_t2.bin`. This covers W6T trainers, W25 gyms, DK League, ET/HS/HH/PG, DT towns, DY city, the opening chains (EK5/RF/RN/TZ/XN), Starfall (XS/UT/XA), OZ, Titans (UN/XD), raids, shops, TMs and every later helper.

`trigger_trainer_battle_global.bin` follows the same rules (same codec, W6C_trigger).

Tools:
- [XS_trigger_compose.py](XS_trigger_compose.py): the composer.
- [XS_trigger_stack.py](XS_trigger_stack.py): the full-stack audit.

The composer's row and merge model matches VX's candidate merger (`VX_candidates.merge_path`, codec `stock_union`) and VX's patch format (`{"append": [...]}`). VX owns the build. This file is the rule helpers follow.

## 1. Why
Only one copy of a trigger table can win at mount. With no `mods_order` the first mod by name wins. The losing copies' rows vanish, with no error.

Today (XS_trigger_stack.py, 2026-12-05):
- **Shared build, proven only:** `ek5` sorts before `w6t-paldea-trainers`, so W6T's 265 trainer rows are not served.
- **Planned install:**
  - the `ek5` mod (opening/XS chain top) wins;
  - 1,433 rows of 11 other families are lost;
  - W21 checks single holders for NPC, flag and spawn tables, but not trigger tables.

  592 private stage folders ship a whole map.

## 2. Ship rows, not whole maps
A stage's romfs must **not** hold `trigger_map_t2.bin` (or `trigger_trainer_battle_global.bin`). It ships, outside romfs, in its layer folder:

```
trigger-provider/trigger_map_t2.bin   your full table, built on the base below (the composer diffs it)
trigger-provider/base.bin             the exact table you built on (stock, or a named provider's table)
trigger-provider/provider.json        {"provider": "<layer>", "owner": "<helper>", "table": "<romfs rel>",
                                       "base": "stock" | "provider:<layer>" | "file:base.bin",
                                       "base_sha256": "...", "note": "<one line>"}
```

Equivalent compact form, the VX patch file: `{"append": [row, ...]}` for pure additions. Rows are W6C_trigger rows, as `W6C_trigger.rows()` prints them.

Changes to existing rows need the full-table form, so the composer can see what you replaced.

Rules the composer enforces:
- **Identity:** a row is (kind, params, n). n counts earlier rows with the same (kind, params); stock has 2 duplicate pairs.
- **Inherited rows:** rows equal to your base's are inherited and are not yours. A table built on an old W6T revision therefore contributes only its own rows.
- **No removals:** you may not remove a row of your base. Refused.
- **Your rows are:**
  - added: an identity not in your base. It is placed right after the nearest preceding base row, in provider order.
  - changed: an identity in your base whose row differs.
- **Chain edits are allowed.** If your base is another provider (e.g. xs-penny-01 on tz-open-06), your change of a row that provider shipped replaces it.
- **Refused collisions:**
  - two providers adding different rows for one identity;
  - two providers changing one row differently.

  The refusal names both providers. Fix it in the stages: merge the rows into one (one row, several branches, each gated on its own flags), or declare which stage replaces the other by making it that stage's base.
- **Same identity is one row.** Several bases' timeup rows (`[71, null]`) are one identity. Write one row with one branch per base; see XS_barrage_release.merge_timeup. Whether Z-A runs every row of one identity or only the first is unproven, so never rely on it.
- **Pre-battle call (flagged, not refused).** Every talk row (kind 1) that starts a trainer battle (cmd 23) must have the stock call `{"code": 22, "params": ["PokemonCenterEvent", "W25C_vs"]}` earlier in the same branch (VT13/VT14; W6C_build wraps it for tf21+).
  - Kind-10 menu results are exempt, because their battle follows the W25C menu.
  - The composer reports `no_prebattle_call` per provider and in the output.

## 3. Existing whole-map stages are read as they are (no rebuild)
For a stage that already ships `romfs/.../trigger_map_t2.bin`, the composer takes that file as the provider table. Its base is chosen in this order:
1. Declared: `name=map.bin@base.bin` on the command line, or `provider.json` base.
2. Otherwise detected, VX `find_base` rule: the revision whose every row the stage keeps, with the fewest changed rows. It is chosen among stock, every census W6T/W6C stage map and providers listed earlier (acyclic). See `XS_trigger_stack.own_base`.

Detected bases on the current stack:
- W25, HS, HH, DK and OZ sit on `w6t-03-t1-f3-r2-tf20`;
- ET sits on `-tf21`;
- KZ sits on `-tf4`;
- xs-penny-01 sits on tz-open-06, and tz-open-06 on ek5@c87.

With bases read this way, the full stack's refusals drop from 2,425 to 231 (section 5).

Whole-map stages may stay until their owner reships them as rows. A new stage must use section 2.

## 4. Order
Composition base = stock `trigger_map_t2.bin` (w9/za/files).

Provider order is explicit. It is the order of `providers` in the composed layer's `compose.json`:
- opening chain;
- then W6T trainers;
- then the families in W21 step order.

Order only decides where added rows sit relative to each other (and therefore which of two first-match rows runs first). It never decides a collision: collisions are refused.

## 5. Current refusals (must be resolved by owners before a composed release map exists)
Full list: `D:/Games/Paldea/temp/xs/tc/stack-based.json`, with up to 3 example row pairs per stage pair. 231 rows across 15 stage pairs. Main groups:
- **126 call-only:** ET r1-tf21 (has the call) vs the tf20/tf22 W25/HS/HH/DK/PG copies of the same gym and League rows (no call). These disappear when those stages are rebuilt on the pbc1 base (VT14).
- **105 parallel edits:**
  - gym reception/waiter rows: W25 vs HS/HH/PG;
  - Katy's leader row: W25 vs DK/KZ/PG/ET;
  - E4 Rika: ET vs KZ;
  - Mom upstairs: ek5@c87 vs ek5-tf21-wc;
  - the opening-chain variant: ek5-tf21-wc vs tz-open-06;
  - Arven's Klawf row: un-titans-06 vs xd titan-talk/herba-grant;
  - Iono's row: HS vs HH.

  Each needs its owner to merge the two versions into one row, or to declare which stage replaces the other.

## 6. Hand-over
VX builds the composed layer (`D:/Games/Paldea/temp/xs/request-vx-trigger-compose.md`). Until it exists, no release or QA stack may mount two whole-map stages at once without a composer run.
