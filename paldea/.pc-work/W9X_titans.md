# W9X · Titans in the imported Paldea world

Static child report, 2026-12-01. No game, lock, compiler or commit. Tool: `.pc-work/W9X_titan.py`. Stage: `D:/Games/Paldea/pc-agent-20261114/private/w9x/klawf-01`.

## 1. Native results so far

- **No Titan has fought in its Paldea location.** No run has used the Paldea world (`p1_wrld`/`p1_wrlv`) with a W9 boss. Every W9 boss run used a stock Z-A arena or Lumiose Wild Zone 1.
- **`eu-dragon-clear-fa01` (FA/EU Dragon clear) has not run.** There is no `unified-za-qa/eu-dragon-clear-fa01` and no earlier `eu-dragon-clear-a01`. Its arena chain is the stock Lumiose arena (the `t1tc-10` route), not Casseroya Lake.
- **Passed Titan-related runs.** `w9-absol-t1tc-10` played the CR02 Dondozo → Dondozo → Tatsugiri chain in the stock arena. `t1rt-10`, `t1y-10` and `t2p-10` all exited 0. Earlier, `w9-wz-titan-02` and `w9-wz1-titan-01` spawned Dondozo on the Lumiose Wild Zone 1 field spawners. In those runs the giant size was unconfirmed and lock-on had problems (W9-HANDOFF, 2026-11-30).
- **Not yet tested.** No W9 run has used a W12-only species as the boss. `t2p-10` states that it "does not activate the W12 bosses", and the CL and CV Poco raids have not run.

## 2. SV-only Titans and the trainer-path model problem

| Titan | Dev | Z-A model | Stock Z-A model? | Violet battle point (nushi_*_010 → 020, Violet fixture) |
|---|---|---|---|---|
| Klawf | 962 KEGANI | pm1066_00_00 | no, W12 | (3362.25, 141.08, −1952.35), yaw 1.835 → (3380.88, 135.16, −1935.89) |
| Bombirdier | 959 KOUNOTORI | pm1063_00_00 | no, W12 | (527.21, 413.57, −2299.51) → (517.18, 385.99, −2319.06) |
| Orthworm | 944 MIMIZU | pm1048_00_00 | no, W12 | (3853.04, 154.77, −2973.94) → (4011.64, 113.93, −3080.07) |
| Iron Treads (Violet) / Great Tusk (Scarlet) | 986 BDONFAN / Great Tusk | pm1090 / pm1082 | no, W12 | (654.15, 209.4, −2822.59) for 1090 and (628.05, 206.6, −2822.59) for 1082 → (554.22, 162.93, −2749.76) |
| Dondozo, then Tatsugiri | 931 / 952 | pm1035_00_00 / pm1056_11_00 | **yes**, stock | Dondozo (1629.68, 19.19, −3970.0). Tatsugiri decoys `sushi_dammy_*` around (1630–1700, ~52, −4010 to −4090) |

The SV → p1 transform is the identity (W6T `to_za`). The points come from the `nushi_<key>_0x0` `pre_start`/`main` trsog `trinity_ObjectTemplate` poses. The probe script is `scratchpad/nushi_pos.py`, which uses the W6T `sv_actors` decoder.

**Read paths compared.**

- **Trainer path, which fails for SV-only species (W6C Fixes 15–19).** The read goes `wild_single/<dev>` (W16) → loose `pm####.trpokecfg`, then nothing. The packed stock shape is a single `base.trmdt` pack read.
- **W9 boss path, working with stock species.** `t1tc-10` reads `ik_pokemon/data/pm1035/pm1035_00_00/pm1035_00_00_bousou.trpokecfg` (loose, CR02), and `t1rt-10` reads `pm0445_00_00_bousou.trpokecfg`. Each model then comes from its stock pack. The boss path therefore starts with a loose cfg, as the trainer path does. No log shows how it fetches a model for a species that has no pack.
- **W12 wild-spawner path, which works for SV-only species.** In `w12-spawn-zone-01`, `pm1030 trpokecfg` is followed 9 ms later by a loose `trmdl`, then `trskl`, `trmtr`, `trmsh`, `bntx` and `base.trmdt`.
- **Expected result.** A field Titan (Rogue encounter on a Pokémon spawner) is created by the spawner, which is the path that already loads W12 models. That makes the trainer problem unlikely, but nothing has proven it yet. Four of the five Titans are W12 models; Dondozo and Tatsugiri are stock. The arena boss route (command 39 → boss row) is a separate creation path and is untested with a W12 boss.
- **What W9X reads.** The run checks for `pm1066_00_00_bousou.trpokecfg` followed by `pm1066 trmdl/trskl/base.trmdt` (works), or for the cfg followed by nothing (the same failure as trainers).

## 3. Spec: Klawf at its Violet point (field route)

- **Files.**
  - Spec: `.pc-work/W9X_w9x-klawf-a01-spec.json`.
  - Plan: `.pc-work/W9X_w9x-klawf-a01.json`.
  - Slot label `paldea-unified-za-w9x-klawf-a01`, QA label `w9x-klawf-a01`.
  - Stop f15800, 18 captures, `trace_reads`, `supplied_save_seed lumiose-open-01`, env `FT_BC=on`, `W4T_IDX=keep`.
- **What is mounted (`W9X_titan.mount`).**
  1. FT_light: p1_wrlv with BC5. Preflight requires `w4v.plans.w4t.revision == w4t-2`, the st02 composition from 2026-12-01 09:44Z. The arrival point (3380.0, 137.519, −1932.0) is about 27 units SE of Klawf.
  2. The W12-02 models (`mount_w12`). The 27 textures recovered by FP (FP_fixes.md) are placed into the same mod folder.
  3. EZ W16 v6. It includes `wild_single/0962_00_00.bin` and `chara_anime/0962_00_00.bin`.
  4. `paldea-bosses-plain-cr02` (manifest pinned `988421a1…`), except its `field_scene_area`. That file would collide with the W4 area registry, and the arena areas are unused here.
  5. The W9X carrier.
     - CR02's `pokemon_spawner_data` and `pokemon_spawner_transform` tables, each with one appended row. Spawner `id_spn_w9x_klawf_0000001` points to `btl_ect_pld_titan_klawf_01`. The transform puts it at Violet's point with yaw 1.835.
     - Stock `field_wild_zone` and `wild_zone` tables, each with zone `w9x1` added on `p1_wrlv`.
     - The BD smoke scene layout: `p1_wrlv_zone` container, zone, gimmick, waza_gimmick, field and spawner leaf.
     - A private patch to the p1_wrlv root that links `p1_wrlv_zone`. Every write first unlinks the target, so hard-linked staging is never touched.
- **Input.** The W4/W6C BOOT sequence, then a camera pan and a walk in. After that come 15 lock-on cycles from W9_fight_input: fresh ZL, spaced Y/X/A/Y-or-B, back off and roll.
- **Static checks.**
  - `W9X_titan.py check` OK: the rebuild equals the sealed stage.
  - Dry mount of CR02 + W9X into a temp folder: 527 files linked.
  - No logical-path overlap between CR02, W12-02, EZ and W9X.
  - The p1_wrlv root has no zone link before the patch.
  - `za_w4_area_layer.route` accepts the arrival point.
  - `BF_spec_lint.py` (plain) is **OK**, with one warning: the existing p1_wrlv town path reaches 250 characters.
  - `--deep` reports **8 strict misses**, all in W12-02 DLC-form materials that this run does not use: pm1120_12/13/14 (Ogerpon masks) and pm1134_12. Each points to `../pm<base>_11_00/*.bntx` textures that are missing from both W12-02 and the FP revision. None of them is pm1066 or any Titan.
  - Before the FP textures were added, deep reported 29 materials across 17 forms. That gap belongs to W12/FP and is not a W9X defect.
  - Stage manifest SHA-256 `83bc5347…`, 43 members (14 W9X, 2 merged CR02 tables, 27 FP textures).
  - Ready list: `D:/Games/Paldea/temp/w9x-ready.txt`.
- **Lint support.** `BF_spec_lint.overlay_manifests` now knows `w9x_ingredient`: W9X, CR02, W12-02, EZ and p1_wrlv. `FO_refcheck.manifest_rows` now strips a leading `romfs/` from W12-02 rows. Before that fix, every W12-02 file was checked under a wrong `romfs/` logical path, which produced 1,000 false "unresolved" hits.
- **What to look for.** The world loads without exit 3, and Klawf is present and visible on the rock, giant, by f9300–9750. Then the lock-on diamond and HP bar appear, and damage lands both ways. In the reads, look for the `pm1066` cfg followed by the model, and for `wild_single0962`.
- **Known risks.**
  - A live Pokémon spawn on a p1 carrier has not been seen yet: `bd-poco-v04` reached spawner setup, but its captures ended. A run with no Klawf and no `pm1066` read therefore points first at the carrier, not the Titan. The control is a BD/ED Poco spawn.
  - WZ showed a problem with lock-on re-acquisition.
  - p1_wrlv includes the `town` layer; Cortondo (02_03) stalled on load in fk-ct. Klawf's tile is 06_03, far from Cortondo.
  - The camera starts with an unknown facing.

## 4. Plan for all five

1. **Run W9X Klawf** (above), the gate for everything else. If it passes, phase 2 is the same tool with `ENC = btl_ect_pld_titan_klawf_02` at the `nushi_iwa_020` point (3380.88, 135.16, −1935.89).
   - If Klawf spawns but stalls after the cfg (the trainer pattern), apply the W12P fix for packed `base.trmdt` / loose model requests to the boss cfg path as well. W12P_fs_packs already packs SV species for trainers; the same packs cover pm1066/1063/1048/1090/1082.
   - If nothing spawns, debug the p1 carrier first with a stock species: the same tool with a Z-A encounter.
2. **Generalise `W9X_titan.py`** to a `TITANS` table, one carrier object per phase in one zone. The 11 CR02 phase rows are `btl_ect_pld_titan_<t>_0N`. The points are the Violet table above, with Iron Treads or Great Tusk chosen by edition (the CR02 edition filter). Keep object names 21 characters wide, `spn_w9x_<t>_<nnnnnnn>`.
3. **Phase gating (W7).** Phase 1 spawner `activationCondition` = NOT `FSYS_YMAP_SCENARIO_NUSI_<T>`. On the KO, a kind-20 trigger on the encounter sets the flag and the phase-1 Titan flees. Phase 2 needs the flag set and `_02` not set. Its KO runs EU/PG `VS_NUSHI_<KEY>_2ND_FINISH_WIN`, then the Herba scene (EQ/EX).
4. **Dondozo/Tatsugiri** use stock models, so this is the lowest model risk. Field Dondozo is proven in WZ. The chain is Dondozo 01 → 02 → Tatsugiri. In the field, Tatsugiri spawns after the Dondozo 02 KO at a `sushi_dammy` decoy point, using the same flag pattern.
5. **Still open.**
   - The Titan giant-scale hook: W9 Remaining, and WZ did not confirm the giant size.
   - Arven as a field ally from phase 2 (a W7 ally follow).
   - Making Titans despawn when not the current story step.
   - The arena route stays the fallback for raids only.
