# CU · Starmobile forms

The CU delta is a separate step after CS seals `w12-sv-pokemon-03`. The converter reads that stage and writes only the five models and replacement tables under private `chatgpt/CU/port-01`. CS can include the delta against the same manifest SHA-256 without editing its sealed output.

The five SV boss rows use Revavroom, national number 966 and internal `DEV_ENZIN2` key 943, forms 1–5. The local SV vehicle archive supplies one 155-bone chassis rig, assembled Revavroom and Varoom meshes, five body palettes, and dedicated idle, attack, damage and down clips. The extracted input assigns 112 Z-A animation slots to the vehicle's own clips and resolves 88 unique textures. It borrows the Genesect animation system already used by W12 Revavroom. Less-specific slots reuse vehicle motions. The five palette assignments are inferred from albedo colors and need visual confirmation. Separate flags, speakers and other props have no verified attachment mapping in this pass. The personal rows use the crew's SV types and the existing Revavroom stats. W9 preserves the crew HP plans and stages the exact Torque IDs from W20 moves-03.

| Form | Boss | SV palette | Torque ID |
| --- | --- | --- | --- |
| 1 | Segin | `tex_00` | 897 |
| 2 | Schedar | `normal` | 896 |
| 3 | Navi | `tex_03` | 898 |
| 4 | Ruchbah | `tex_01` | 900 |
| 5 | Caph | `tex_02` | 899 |

## Lead run order

1. Seal CS W12 -03 and run [CU W12 conversion](CU_w12-convert-01-spec.json). It uses W12's Blender Python and Lumiose Toolkit and must run in the lead slot because the toolkit invokes `flatc`. It checks all five model and animation sets and seals a separate delta. The current specs use the retained Violet QA fixture. The local extraction and W9 scripts resolve the player's selected source in ordinary use.
2. Run [CU Segin fight](CU_w9-star-cu01-spec.json) after conversion. It preserves CR `t1y-10`'s private save seed, controller, 18 captures, stop at f16700 and 908-second timeout. The mount pins the CS manifest, CU extraction, CU delta and moves-03. Inspect the vehicle and texture reads, visible idle, Wicked Torque, hit reaction, faint and win flow. The fight uses the CR QA HP tuning and no trainer damage.

## Static results

- [Source extraction](D:/Games/Paldea/pc-agent-20261114/private/chatgpt/CU/input-01/manifest.json) validated all 845 prepared model files. [W12 support inputs](D:/Games/Paldea/pc-agent-20261114/private/chatgpt/CU/w12-01/manifest.json) pin the five types and the Z-A wild behavior donor.
- Stock and Compass each retain CR's 114 arena phases and add five Team Star phases with five hash-checked `_bousou.trpokecfg` files. The production entry routing still depends on W7 and W4. [Stock](D:/Games/Paldea/pc-agent-20261114/private/w9/staging/w9-boss-cu01/overlay/overlay-manifest.json) · [Compass](D:/Games/Paldea/pc-agent-20261114/private/w9/staging/w9-boss-c-cu01/overlay/overlay-manifest.json) · [Fight](D:/Games/Paldea/pc-agent-20261114/private/w9/staging/w9-star-cu01-qa/overlay/overlay-manifest.json)
- Both specs passed BF lint. Readback confirmed the three Segin test encounters and Torque 897, all five production Torque IDs, and the moves-03 learnset merge on its sealed W12 -02 fixture. The W12 worker imports under Blender Python. W12 -03 conversion, rendered vehicle behavior, collision fit and crew palette confirmation are pending the lead slot.
