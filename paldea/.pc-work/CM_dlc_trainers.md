# CM · Kitakami and Terarium trainers

Static work on W6T for `p1_dk1b` and `p1_db2b`. Native qualification belongs to the lead after W6C NPC proof and the corresponding W4D stage job.

## Source census

The selected SV copy contains `su1_world_trainer` and `su2_world_trainer` beside the base `world_trainer` scene. Their FieldBattleTrainer actor names join the shared `trdata_array`. The Violet 4.0 fixture has 35 placed Kitakami singles and 60 placed Blueberry League trainers, all doubles in stock. Both scene variants contain the same class counts.

Compass reads the validated Violet delta through `sv_source.compass()` and `read_layered()`. It makes nine Kitakami trainers doubles. The 60 Terarium field trainers are still doubles. The shared roster also contains `su2_bukatu_*` challenge rows. Those rows have no actor join in the Terarium trainer or resident NPC streaming scenes. The League Club visitor machinery is attached to the clubroom scene. CM uses the placed world actors and their joined rosters.

## Conversion and save budget

CM appends the DLC rows to the selected Paldea profile. It reuses W6T's talk, EventBattle, win flag, AI and reward conversions. Spawners keep GluePlugin `c9a177e998aa44e4873c43e9ab57ba9e`. Placement keeps world X/Z and source yaw. The W4 ground helper samples DLC-prefixed tiles and uses the original actor Y when the heightfield disagrees or has a hole.

DLC teams use the exact species and form keys in the sealed W12-02 model catalogue, including remapped slots. The manifest lists each excluded trainer and the reason. The Paldea portion retains its original profile policies.

| Violet fixture profile | Kitakami added | Terarium added | DLC doubles skipped | Kitakami missing-form skips | Event flags used | Free |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stock | 32 | 0 | 60 | 3 | 1,809 / 2,048 | 239 |
| Compass | 22 | 0 | 69 | 4 | 1,758 / 2,048 | 290 |

The counts include 1,527 stock flags and either 250 Paldea stock flags or 209 Paldea Compass flags.

Across otherwise eligible singles, the missing exact models are Tauros, Sandshrew, Vulpix and Geodude in stock, and Sandslash, Vulpix, Geodude, Rockruff and `DEV_rBASURAO2` in Compass. Each is form 1. One skipped roster per profile contains two missing models.

## Private stages

From the repository root, call `W6T_trainers.py --dlc --stage` for Compass or `W6T_trainers.py --dlc --stock --stage` for stock with the Codex Python and `-B`. Use stock with Scarlet. Replace `--stage` with `--check` to reproduce the files in memory or `--specs` to generate the lead controls. The combined mod supplies the global trainer/flag tables for all three areas. Mount one W6T mod and one W12 model layer.

| Private D: folder | Files | Manifest SHA-256 |
| --- | ---: | --- |
| `w6t-dlc-01` | 748 | `ae271318b27dc415cec0ed8174725563e64bf3509efe1c6edb031f449ab3558e` |
| `w6t-dlc-c01` | 634 | `a584b36e460ad0dfd3dddd65f0ff1b3fbacbabc50445590aa1f2ccc944d028fb` |

## Lead runs

First confirm W6C `npc-proof-01` shows the new NPCs. Stage `unified-za-w4d-k1b-st01` for Mossui and `unified-za-w4d-b2b-st01` for the plaza. The controls use hidden, muted QA with a private `lumiose-open-01` save copy and hard-linked world assets. The mount copies the roots before appending the W6T link and uses W12-02.

| Arrival | Compass | Stock | Expected observation |
| --- | --- | --- | --- |
| Mossui | [c01](CM_cm-k1b-mossui-c01-spec.json) | [s01](CM_cm-k1b-mossui-s01-spec.json) | The arrival is within talk range of `area02_dlc1_trainer_j_child_m`, the closest eligible trainer to the W4D Mossui view. Confirm court entry and team. If the input wins, confirm the won flag suppresses another battle. |
| Terarium Central Plaza | [c01](CM_cm-b2b-plaza-c01-spec.json) | [s01](CM_cm-b2b-plaza-s01-spec.json) | Arrive at the W4D plaza view and verify the trainer container loads empty. A battle replay needs a supported placed single or native doubles support. |

The Mossui replay starts at `(997.029, 123.359, -479.104)`, about 76 units from the W4D town view. The plaza replay starts at `(1136.61, 177.269, -909.77)`.

## Verification

Both DLC stages reproduce byte-for-byte, as do the two existing Paldea stages. The W6T unit suite passed 14 tests and the W4 height suite passed six. The W6C binding audit checked 287 stock and 236 Compass spawners, including the five W6C spawners in each stage. An in-memory root round-trip found the staged container for both DLC areas.

All four specs pass `BF_spec_lint.py`. Their dry checks verified both travel tables and each profile's staged files and model manifest. The versioned W4D worlds are pending, so the real root copies and gameplay remain for lead qualification.
