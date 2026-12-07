# NL: clone t2p-08 for Absol / Flygon Mega — BLOCKED (2026-12-02, static)

- t2p-08 (`unified-za-w9-absol-t2p-08.json`, spec `-spec-08.json`, runner run_lead_qa.py, seed `supplied_save_seed: absol-pre-01`,
  overlay `w9_boss_ingredient: paldea-bosses-plain`, stop 16700, no function_profile) is the scripted Rogue Mega Absol story fight (Ev_m03_3000/3005).
- The Mega'd partner there is **AZ's story-lent Lucario (Lv28, 85 HP)**, NOT a party member: absol-pre-01 party = Bayleef 31, Charmeleon 31,
  Manectric 27, Haunter 32, Pidgeot 37, Gyarados 31 (LH_party.py). Editing the save party cannot replace the lent Lucario, and LH_run.py
  only supports the stock-wild-target-01 seed (`'supplied_save_seed' not in control` is asserted).
- No hook/table in .pc-work swaps the lent Lucario's species/item (W9T_tera.md:282, W9T_merge.md:63 say it has no party row; the
  scripted Mega sequence is authored). So "only swap the partner" is not a data edit; it needs a native/battle-data hook that rewrites
  the lent actor to Absol+Absolite / Flygon+Flygonite (+moves, Mega row 359/677, 2686), or the Mega-Absol fight is the wrong carrier.
- Options: (1) keep t2p-10/t2p-08 replay as the visible-Mega regression (Lucario) and prove the Mega *pipeline* there; (2) lead picks a
  host hook for lent-partner override (find the lent-party source in Ev_m03_3000 battle setup), then clone t2p-08 inputs unchanged;
  (3) use the stock-wild-target seed but fix the encounter (Whirlwind-free forced target, deploy partner before aggro) — NL/ND route.
- Nothing built; no specs written; D:/Games/Paldea/temp/nl-new-specs.txt not created.

## NM (2026-12-02, static): ND route + NJ target + evidence-based send-out
- Send-out evidence: ZL lock-on alone deploys the partner (route-03/nd-01 f3400/f3470: Absol HUD + deployed glyph in slot 2, no R/ZR yet).
  R (FIELD_ITTEKOI) at nj-01b f5340 / nd-01 f5750 deployed nothing; ZR (FIELD_POP_PARTNER, pad 9) opens the catch-ball throw and spends a ball
  (nd-01 f3580, route-03 f5935/6030). Post-dawn the partner is back in its ball (slot-2 face + up glyph); nd-01 never re-locked because the
  camera faced the flower stall (f6650) while the Alpha attacked off-screen. NM sends no attack moves (keeps the Lv12 target alive; pad codes 2/3 also map to MENU/MAP in Ingame).
- NM_{absol,flygon}_mega_01(.json/_spec.json), runner NM_run.py (wraps NJ fixture/mount; asserts ND lead-in, no R/ZR after f3500, profile ≤1400).
  Input = ND verbatim to 5600:STICK_UP:120, then STICK_45:24 toward the far crosswalk, 13× (ZL 270 + RSTICK:6 at +200) every 300 from f5760,
  STICK_45:15 in the first three gaps. Captures 5300/5740/5800/5870/5955 (send-out) + click+50 ×13; profile 7100-8500; stop 9800.
- --check + BF_spec_lint OK both. Unverified: lock range/facing after the 24-frame turn, gauge fill time post-dawn, Flygon HUD.
- nm-01 (lead): ZL locked the Lv12 Fletchling f5955→end, ~15-20 m away, but Absol stayed in its ball (slot-2 up glyph): ZL does NOT deploy post-dawn.
- **Send-out = D-pad UP** (the up glyph is the D-pad prompt): delibird live-01 (mega-delibird-integration-01/gameplay-replays/live-01) f4450 in ball,
  UP:10 at f4490, f4730 deployed glyph + HUD, f5000 Delibird standing beside the player. DOWN glyph while out (recall, presumably).
- nm-02 = nm-01 + 5340:UP:10 (idle post-dawn field), STICK_UP:150 at 5800 and :60 at 6080 inside the first two ZL holds (walk in on the lock),
  no gap turns, X attack only in holds 9-13. Captures 5345/5420/5760/5900/5990/6100 + click+50 for clicks 2-13. --check + lint OK.
- nm-02 (lead): UP deploys Absol; palette + gauge ring f6100→end, ring ~3/4 with an R glyph; the 5 late X (Night Slash) presses left the hovering
  Fletchling at full HP (no landed hits). Gauge fills by landing moves (delibird live-01 also shows pink Mega-shard crystals in WZ2).
- nm-03: target = Lv100 non-Alpha **Skarmory 227** (Z-A dex present; Steel/Flying keeps a flying spawn; resists Slash/Air Slash), moves
  Leer/Growl/Harden/Iron Defense (status only: no phazing, cannot KO Absol); NM_run picks it for labels nm-03+. Input = nm-02 route, then
  B (Air Slash, ranged) / A (Slash) / B every hold from f6090, R:8 at hold+235 in holds 4-13 (Mega press) + RSTICK at +255 as fallback.
  Captures 5420/6100/6400/6700/6960 + pre-R 7485/8385/9285 + R+40 ×10; profile 6800-8200. NM_run allows R only inside ZL holds, never ZR.
  Unverified: gauge gain per resisted hit, whether B is a move (not dodge) under lock, Flygon palette/gauge.
- nm-03 (lead): Skarmory battle ran, lock lost (camera on a wall), ring unchanged. Ring crops (D:/Games/Paldea/temp/nm02_rings.png, nm_rings.png):
  the gauge is NOT save-frozen — nm-02 ring stays 3/4 to f8110, then fills f8410→f9310 (full, 4th segment pink) right after the late X
  (Night Slash) presses of holds 9-12. nm-02's last click (f9560) with a full ring showed no Mega at f9610 (maybe too early, or wrong button).
  nm-03's B presses are the likely lock-breaker (B/Y without lock = roll; W9_fight_input: "the roll is what turned the camera"). Save scan of
  the seed (186 records, D:/Games/Paldea/temp/nm_seed_blocks.json) found no obvious gauge scalar; not needed now.
- nm-04: nm-02 route + Skarmory; holds 2-5 X/A (no B), holds 6-13 RSTICK +60, R +170, X +230; captures 6100, 7230 + press+40 ×16; profile 7200-8600.
- nm-04 (lead): Mega Absol CONFIRMED (right-stick click f7920). Flygon: HP 285->325 (Mega stats) but camera on a building: frame f7230
  shows the lock jumped to a Lv3 Fletchling by the cafe after a ZL re-press (hold boundary), so the camera followed it.
- nm-05 (Flygon only): one continuous ZL hold 5760-9660, X/A fill to 7600, no R, RSTICK 7700/7920/8150/8700/9200, captures dense 7650-8400.
  The runner has no right-stick tilt token except RSTICK_LEFT, so no re-aim; the continuous hold is the camera fix.
- Portrait: AR icons-ar-01 has Mega Flygon icons (pm0330_51_00_00_{0,1}.bntx, form 1, group "custom"), but NF_icons_mount calls
  AR_apply_icons.apply(include_custom=False), so runs keep W12's own pm0330_51_00 icon (different hash: a6ed46.. vs AR 99119b..).
  Fix = mount AR custom form-1 rows for 330 (lead decision; NF/AR not edited here).
- nm-05 (lead): continuous ZL kept the camera on Flygon/Skarmory but the ring never filled (285 HP, no Mega).
- nm-06 (Flygon): the cafe "Lv3 Fletchling" is not an encounter row (W18 table has no other 661 rows; all 130 a0102 rows are Skarmory),
  so it is the save-resident Lv3 Fletchling (pre-dawn target at f3400) and cannot be removed via the table. nm-06 = nm-04 per-hold
  pattern + fill timing, ZL:292 every 300 (8-frame release, W9 -06 recipe) so the re-lock keeps the centred Skarmory; no R;
  RSTICK at hold+60 in holds 6-13 (7320..9420), X top-up +230; captures dense around 7620/7920/8220/8520; profile 7500-8900.
- nm-06 (lead): 8-frame ZL release lost the target from f7640 (worse). nm-07 (Flygon, last tonight): lh-fly-mega-nm-04 input verbatim through
  7920:RSTICK:6 (incl. its earlier R presses and the 7860 ZL:270 hold ending 8130); after it only 8140 STICK_DOWN:20 (face the road),
  8170/8300 L (CAMERA_RESET = pad 6 in HidInputSetting Ingame; untested in a battle). Captures 7770/7960 + dense 8000-8650; stop 8800.
