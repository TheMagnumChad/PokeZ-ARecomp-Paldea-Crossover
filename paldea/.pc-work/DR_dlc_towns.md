# DR · Kitakami and Terarium settlements

**Static implementation complete.** The source-bound fixture builds were created and the final v3 layers were read back on private D:. The W4D2 composed releases and the two native walks are pending. Claude owns the slot. [Builder](DR_dlc_towns.py)

## Field coverage

DR follows the selected SV copy's outdoor SubScene links. It restores the embedded SceneObjects inside templates and retains nested poses, model components, instance lists, ordinary model LODs and animations. It moves inherited render roots out of the old W4D parts by checked source-payload identity and multiplicity. W4D2 continues to supply the resident horizon and water, its five-band CLOD and terrain tiers, plants and converted terrain and landmark collision. The DR physics delta uses per-component SRT v2. The production stage retains the SV materials and applies W4D's 0.02 depth-fade, helper and water-row fixes to new materials. The old fixture layers serve the static checks. [W4D2](W4D2_dlc_parity.md) · [Paldea town implementation](W4Town_towns.md)

| Selected Violet 4.0.0 fixture | Kitakami | Terarium |
|---|---:|---:|
| Outdoor placements projected by DR | 847 | 836 |
| Already visible in W4D and moved into source render grids | 763 | 666 |
| Model files / LOD mesh and buffer pairs | 470 / 1,380 | 409 / 1,217 |
| Material files / total reachable render resources | 473 / 5,787 | 409 / 4,220 |
| Animation controllers / reachable graph, companion and clip files | 28 / 190 | 7 / 48 |
| Positioned roots in the outdoor NPC and trainer scenes | 195 | 239 |
| Nested appearance holders with resolved descriptors and world poses, including service/fieldwork actors | 137 | 194 |
| New converted collision blocks | 84 | 278 |
| Fixture layer files re-read and hash checked | 477 | 588 |

- **Kitakami.** The dedicated Mossui and Kitakami Hall families provide buildings, door leaves, festival stalls and animated paper lanterns. Source terrain-cell families supply Loyalty Plaza, Crystal Pool, Oni Mountain, Apple Hills, Reveler’s Road, Timeless Woods and the remaining mapped field landmarks. The field events add guideboards, signboards, service equipment and the four offering platforms. The platforms' source positions are at Kitakami Hall. The Woods' dedicated fieldwork tent comes from the side-story always group and retains its scale of 1.5, three-axis rotation and collider. A separately named shrine in the Timeless Woods footprint remains unidentified.
- **Terarium.** The field contains Central Plaza, the four biome plazas and their arenas, Chargestone Cavern, Torchlit Labyrinth and the surrounding biome-cell families. Recovered objects include Central Plaza's fountains, monitor chairs, plaza equipment, animated charge stones and torches. Four additional water blocks carry the original pond-water surface attribute. DN can supply the dome centrepiece and regional lighting in the same release. [DN composition](DN_terarium.md)
- **Fields and interiors.** Outdoor movement stays in one registered area per region. The Mossui Community Center has a CE door pair, a room-local return contact and a floor stub. The Academy exterior, entrance structure and sea around it belong to a separate room in SV. DR records the Terarium arrival anchor. [BZ transition evidence](BZ_transitions.md) · [CE door implementation](CE_transitions.py)
- **Source state.** DR projects the festival and fieldwork scenery as a static arrangement. Story-state switching, interactions, script-driven animation selection, NPC behavior, particles and sound still need their owning systems. The independent BZ graph check examined 465 additional Kitakami and 179 Terarium scenario/sound members. Beyond the Woods camp, the directly named field models there belong to temporary picnics and a safety-cone trial.
- **W24 handoff.** Each private `layer.json` has `plan.holders` with the source scene, ordinal, name, full pose, template and descriptors. `plan.appearance_holders` includes the nested transform chain, world XYZ and appearance key. `plan.places`, `plan.placements`, `plan.grids`, `plan.camp_edges` and `plan.doors` retain the source joins. [Kitakami receipt](D:/Games/Paldea/pc-agent-20261114/private/chatgpt/DR/dlc-01/layers/p1_dk1v/fixture-sv-v3-1e32385be9c12aa39f26/layer.json) · [Terarium receipt](D:/Games/Paldea/pc-agent-20261114/private/chatgpt/DR/dlc-01/layers/p1_db2v/fixture-sv-v3-c6af421de71a70e9c575/layer.json)

## Streaming and collider windows

The DR render scenes use the SV grid payloads and original group membership. The field bands use load/unload distances of 220/275, 660/715, 1,870/1,925, 3,135/3,190 and 6,110/6,165. Source CLOD-only bands are provided by W4D2. Event S and M use 95/115 and 220/275. New mesh colliders stream by source band and placement tile. The Woods tent follows its scenario group's field-wide residency. The furthest converted surface extended 0.91 units beyond its assigned Kitakami tile and 5.71 units in the Terarium.

| Estimated fixture window, with unload hysteresis | Kitakami | Terarium |
|---|---|---|
| Peak | **15,219** at (1,225, −725) | **15,936** at (725, −725) |
| Second distinct window | 15,218 at (1,225, −890) | 15,934 at (725, −890) |
| Headroom to 18,000 | 2,781 | 2,064 |
| Near collision fallback peak | 15,218 | 15,934 |

The Kitakami peak loads nine tiles, Mossui and the Hall. The Terarium peak loads nine tiles, Central Plaza and both caves. The calculation evaluates every clipped rectangle boundary and includes resident physics, primitive contacts, the outdoor CE door and the W4D2 hole and tiled perimeter estimates. Both conversions had zero skipped source faces and zero refused blocks. On the final stack the stage counts the sealed tile, place, far and water scene components, adds the effective W4V collider plans and any DN resident blocks, then refuses a result above 18,000. DN's 29 blocks would bring the fixture Terarium estimate to 15,965.

The optional `--mode near` caps new collision bands at 220/275 while keeping the render grids. Where inherited W4D geometry dominates, W4D2's own fallbacks are the tiled world-end shell, a 300-unit place margin or a 550-unit tile half extent on a fresh base. Each base needs its own recount. [W4D2 budget and base fallbacks](W4D2_dlc_parity.md)

## Lead run order

| Region | Prerequisite | Heavy resumable stage | Native walk |
|---|---|---|---|
| Kitakami | [W4D2 Kitakami stack](unified-za-w4d2-k1-stack-st01-spec.json) | [DR Kitakami stage](DR_dr-k1-towns-st01-spec.json) | [Walk into Mossui](DR_dr-k1-mossui-a01-spec.json) |
| Terarium | [W4D2 Terarium stack](unified-za-w4d2-b2-stack-st01-spec.json) | [DR Terarium stage](DR_dr-b2-towns-st01-spec.json) | [Walk around Central Plaza](DR_dr-b2-plaza-a01-spec.json) |

The stage specs allow 3,600 seconds each and write a new private release at `chatgpt/DR/dlc-01/worlds/<area>/overlay`. Identical retries reuse verified layer files and world hard links. A completion manifest becomes visible after the final directory rename. For an already composed DN release, add `--with-dn` and use `release: worlds-dn` in a fresh walk control. Near-mode releases use the suffix `-near`.

Mossui starts at (1,120, 108.732, −461), 3.27 units south of its source footprint. Four opposed walk legs cover both camera axes. The plaza walk starts at (1,000, 152.5, −980) on the apron and traces two circuits. Both starts have support in the v2 index and clear the new mesh collision. Each walk uses a fresh private save copy, internal input, hard-linked assets and a 2,400-second timeout. Mossui has 18 captures and the plaza has 14. Both stop at frame 16,120. [Mossui control](DR_dr-k1-mossui-a01.json) · [Central Plaza control](DR_dr-b2-plaza-a01.json)

The runner checks full reads of the field root, source-family scene and characteristic model. For Mossui it also checks the Community Center door's actual animation graph, companions and clips. Inspect the captures after the initial travel and dawn reload for a Mossui boundary crossing or a circuit around Central Plaza, continuous field control, collision alignment and the absence of a loading screen. These outcomes require the native runs.

Both stage specs pass BF lint. With DR's actual mount registered in BF, the only lint issue on each walk is its pending output manifest. Re-lint after its stage. Static checks covered all 1,065 fixture-layer file hashes and all 468 scene links, the two asset closures with zero missing references, all four CE regression fixtures, sealed-base part counts, preservation of shared hard links and resumption after an interrupted composition.
