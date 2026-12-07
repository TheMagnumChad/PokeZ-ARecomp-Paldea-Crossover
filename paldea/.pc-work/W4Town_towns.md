# W4Town · SV towns inside the seamless Paldea world (Claude child, 2026-11-30)

*Static only: no game, native job, compiler, lock or commit. Game files were only read from the player's own Violet copy. Private output is in `D:/Games/Paldea/pc-agent-20261114/private/claude2/w4town/` (inventory, window report, W4C band cache). No stage was written; sealed `p1_wrld` was only read. Code: `W4Town_towns.py` (new). Shared change: two additive lines in `W4V_layers.py` register layer `town`.*

The user wants Paldea to be one open world with its towns in it, as in SV. SV streams every outdoor town inside `field_outside` (BZ). Only the Mesagoza city is a separate field (`field_main`). The sealed `p1_wrld` kept the towns out because of the town stall. CI then traced the stall to missing animation companions. This layer puts all 12 towns back as a composable W4V layer for `p1_wrld → p1_wrlv`.

## 1. Inventory (read from the player's Violet 4.0 copy)

`--inventory` reads every `town_<code>[_NN]_field_*` scene (umbrella and numbered sections), SV's NPC holder scene and every animation graph's dependencies. The per-root records (positions, templates, models, kinds) are in [W4Town-inventory.json](D:/Games/Paldea/pc-agent-20261114/private/claude2/w4town/W4Town-inventory.json).

| code | town | SV bands with content | static roots kept | promoted doors / templates | Z-A collision blocks | door sheets | NPC holders | anim graphs / files / missing | local lights |
|---|---|---|---:|---|---|---:|---:|---|---:|
| t01 | Cabo Poco | s, m | 107 | 2 / 10 | s 54, m 101 | 4 | 2 | 11 / 70 / 0 | 5 |
| t02 | Los Platos | s, m | 31 | 0 / 3 | s 31, m 16 | 0 | 36 | 5 / 30 / 0 | 0 |
| t03 | Cortondo | s, m | 76 | 3 / 2 | s 70, m 57 | 6 | 60 | 15 / 93 / 0 | 5 |
| t04 | Artazon | s, m, xl (windmill blade) | 139 | 9 / 31 | s 135, m 135 | 18 | 106 | 25 / 158 / 0 | 10 |
| t05 | Porto Marinada | s, m | 82 | 0 / 8 | s 98, m 88 | 0 | 80 | 8 / 48 / 0 | 3 |
| t06 | Medali | s, m | 98 | 17 / 7 | s 106, m 79 | 34 | 82 | 37 / 234 / 0 | 17 |
| t07 | Zapapico | s, m | 104 | 2 / 12 | s 58, m 114 | 4 | 59 | 10 / 62 / 0 | 3 |
| t08 | Montenevera (Glaseado side) | s, m | 61 | 4 / 21 | s 31, m 50 | 8 | 30 | 19 / 127 / 0 | 9 |
| t09 | Alfornada | s, m | 74 | 5 / 16 | s 82, m 76 | 10 | 69 | 17 / 107 / 0 | 6 |
| c01 | Mesagoza exterior (gates, walls; the city stays its own field) | resident, s, m | 296 | 46 / 12 | resident 109, s 320, m 205 | 93 | 4 | 48 / 308 / 0 | 24 |
| c02 | Cascarrafa | s, m | 153 | 22 / 49 | s 175, m 144 | 44 | 182 | 59 / 386 / 0 | 25 |
| c03 | Levincia (3 sections) | s, m, l | 349 | 30 / 120 | s 291, m 298, l 13 | 62 | 186 | 90 / 561 / 0 | 30 |
| **all** | | | **1,570** | **431** | **2,936** | **283** | **896** | **344 / 2,184 / 0** | |

- **Glaseado.** Glaseado Mountain has no town scene in `field_outside`. Its snow settlement is Montenevera (t08); the mountain itself is tile terrain plus W4C/W4V detail.
- **Clods.** Each town's `clod_streaming_m` and `clod_far_streaming_m` scenes are SV's LOD models. W4V `clod` draws them (see §2, clod takeover).
- **NPC holders.** No town scene holds NPCs. SV keeps them in `streaming_event/world_npc` (event s grid, 95/115). It has 916 `ObjectTemplate`s, and their names carry the place code (`c02_lower_tr0860_hunkm_No001`). 896 fall in the 12 towns. 20 are outside them. Each row records its name, `.trsot` template, `.ccdatam` model, full SRT and behaviour script, for W24. Nothing is imported.
- **Doors.** 283 map-change door sheets, with position and template. CE keeps the doors as its own stubs, and no interiors load. The door leaf model itself is imported as static geometry (closed), so a building never shows a hole.

### What SV keeps on town objects, and what is done with it

Z-A's part path (W4_city filter, then the `W4_area_scene` readback) accepts SceneObject, Model, ModelInstancer, Animation and Collision only. Read as authored, SV's towns would lose most buildings:

- **Buildings carry a `LightApplierComponent`.** It holds `env/fel/fel_<building>.trlgt` local lights, next to a `pe_SimpleNode`. W4_city dropped the whole root because of the applier. This affects Cortondo's gym, bakery, sandwich shop and deli, 146 roots in Levincia and 60 in Cascarrafa.
- **Door leaves, fountains, vending machines, windmill blades and tree-shake palms are `ObjectTemplate`s.** They hold an embedded SceneObject (slot 5) with Model, Collision and Animation, plus scripts, trigger volumes, particles, audio and nested event templates.

`transform()` strips those extra components and promotes every model-bearing template to a plain SceneObject, using its own embedded SceneObject (FlatBuffer with its SRT). The stripped components are: light applier, property sheet, script, scene point, sensor override, collision event trigger, trigger-only colliders, env/AI sound, audio, particle and nested object template. After this, every remaining root in all 12 towns passes W4_city's static filter. `--check` confirms that W4_city keeps exactly the transformed root count on Cortondo s/m (62/62 and 14/14).

What is recorded but not imported:
- the local lights (`.trlgt` list per town; a W11/BC lighting follow-up; `W4TOWN_LIGHT=keep` is reserved and needs the readback set in `W4_area_scene` to accept the applier);
- the chimney and fountain particles;
- scripts (vending, tree shake, the Cascarrafa water lifts' scripted motion: the lift models are kept).

## 2. The `town` layer (`p1_wrld → p1_wrlv`)

| Piece | Form |
|---|---|
| **Render part** per town × band | `world/ik_scene/field/unity_output/p1_n<code><b>_` (b = r s m l x). Built by W4's own part path (`W4_area_scene.build`, stock envelope, W4_city filter) from the transformed scenes. `W4_PLACE_COL=za` detaches SV's colliders. `W4_ANIM_COMPANIONS=1` stages every `.tracs/.tracl/.tracp/.tracr` companion and `.tracm/.tranm` clip. A readback (CI's `animation_tree`) then walks every staged `.tracn` and refuses a part with a missing dependency. The inventory found 344 graphs and 2,184 files, with 0 missing. |
| **Streaming** | One always-loaded block per part: `area/p1_wrld/sub_scene/p1_nb<code><b>_`, a Lumiose-style ConditionalStreamingGroup. Its box is the band's own scene bounds + SV's band radius: s 220, m 660, l 1870, xl 3135. Unload adds SV's own 55 hysteresis; height is 500 ± 1500. SV `resident` scenes (Mesagoza exterior) are always loaded, as in SV (`W4TOWN_RESIDENT=xl` streams them instead). The blocks are root links of the composed root. Nothing in the sealed world changes. |
| **Collision** | SV colliders with the per-component SRT (`W4_SRT_VERSION=2`, Ry·Rx·Rz, W4C `scene_col_refs`), deduplicated by placement and encoded as Z-A blocks (`p1n<code><b>_terrainNNNN`). Default `W4TOWN_COL=sv` puts them in each band's own part, so they load at SV's distances. Fallback `near`: one collision-only part `p1_n<code>k` per town at `W4TOWN_COL_RADIUS` (660), with the render parts visual only. `W4TOWN_COL_BANDS` drops bands (e.g. `resident,m,l,xl` = no small-prop collision). |
| **Materials** | SV model materials kept (W4T rule). Every staged `.trmtr` with depth-fade or camera-fade helper rows goes through `W4D_fixes.render_fix`: `DepthFadeDistance` 0.02 instead of dither stripes, helper rows invisible. That step needs W4D's flatc round trip, so it runs in the slot job only. If the sealed world or another layer (detail, w4c, w4t) serves the same path, the fixed file is listed in `replaces`. `W4TOWN_MAT=keep` = raw. |
| **Clod takeover** | W4V `clod` (streamed) keeps a town's near clods as always-drawn carriers inside the `l` band when the base has no town block. With the real buildings imported they would overlap them. The layer moves those near clods into the town's own m block as CombineLODs, with the clod layer's own `l`-band draw distance. They are hidden once the town detail streams in: the W4 HLOD rule, and W4V clod's own placement for staged towns. The clod layer's near town scene is served empty through `replaces`. Far proxies stay in the clod layer. `W4TOWN_CLOD=keep` turns this off. It is active only when the clod layer is `streamed`. The currently staged clod layer is the old `near` level, and the slot job restages it first. |
| **Not touched** | Doors stay closed leaf models, CE stubs. NPCs are recorded for W24, not imported. Mesagoza city stays SV's separate field (CE gates). |

Path checks: there is no Z-A catalogue overlap on any built path. The block, part and collider stems (`p1_nb*`, `p1_n*`, `p1n*_terrain`) are new.

**Dry builds** (`--dry-part`, in memory, nothing written):

| Part | Collision blocks | Render files | Static roots | Animation graphs → files | Size |
|---|---:|---:|---:|---|---:|
| Los Platos m | 16 | 155 | 4 | 2 → 12 | 8.8 MB |
| Cortondo s | 70 | 992 | 60 | 8 → 50 | 18.2 MB |
| Levincia m (3 sections) | 293 | 2,652 | 214 | 83 → 519 | |
| Mesagoza exterior resident | 109 | 80 | 7 | none | 64.8 MB |

All have zero Z-A overlap and zero missing animation dependencies.

## 3. Collider windows vs 18,000

The sweep runs on a 25-unit grid over the whole map. It counts the sealed tile parts, W4C model blocks (detail visual-only, as staged) and every town part whose box contains the point. Report: [W4Town-window.json](D:/Games/Paldea/pc-agent-20261114/private/claude2/w4town/W4Town-window.json).

| Configuration | Worst window | Where | Town share there | Grid points > 18,000 |
|---|---:|---|---:|---:|
| Base only (tiles + W4C, all bands) | **18,851** | (3650, −3150) 07_06 | — | already over (W4C's own estimate was ≈19,050) |
| + towns, `sv` (default) | 19,385 | (3650, −3150): Zapapico m, Levincia m + l | 425 | 108 |
| + towns, `near` | 19,625 | same | 774 | 243 |
| **W4C fallback `W4C_COL_BANDS=m,l,xl,xxl` + towns `sv`** | **17,660** | (3650, −3150) | 425 | **0** |
| W4C fallback + towns `near` | 17,900 | same | 774 | 0 |
| W4C fallback + towns `sv`, no town `s` collision | 17,660 | same | 425 | 0 |

The rows below the worst one with the W4C fallback and towns `sv` are 16,596 at (4150, −3150) (Levincia m + l) and 16,596 at (4250, −3350). The largest town increment anywhere is 851 blocks at (3800, −2200): Artazon m, Zapapico m and Levincia s/m/l. The window total there is 14,948. The always-loaded Mesagoza exterior adds 109 everywhere.

- **The limit is set by the base world, not the towns.** The worst windows sit on W4C's 07_06 rock and cliff tiles. Towns add at most 425 there.
- **The stage spec therefore sets W4C's own documented fallback, `W4C_COL_BANDS=m,l,xl,xxl`.** Small-rock collision is lost on the tiles, and the private ground index keeps every band. With all towns at SV distances, nothing exceeds 18,000. The worst window is 17,660, which is 305 under the proven 17,965 of `p1_reg1`.
- **If the lead prefers to keep W4C's s-band rocks,** the towns cannot fit near 07_06 under 18,000 in any town mode. The cause is the base.
- **Further town fallbacks:** `W4TOWN_COL_BANDS=resident,m,l,xl` (no small-prop collision, 2,936 → 1,485 town blocks; it does not change the worst window), then `W4TOWN_COL=near`.

## 4. Specs (lead slot; hidden, muted, private save copy, ordinary lock)

1. **[unified-za-w4town-wrld-st01-spec.json](unified-za-w4town-wrld-st01-spec.json)** (`paldea-unified-za-w4town-wrld-st01`).
   - Slot job, 3,600 s, heavy and resumable per part. Rerun the same spec if it times out.
   - It runs `W4V_layers.py --stage-apply p1_wrld lod,water,clod,detail,wmat,w4t,w4c,town` with `W4V_DETAIL_COL=none`, `W4_SRT_VERSION=2`, `W4TOWN_COL=sv` and `W4C_COL_BANDS=m,l,xl,xxl`.
   - Layers already staged are kept: lod, water, clod and grass when current; detail, w4c and w4t resume per tile.
   - It builds about 27 town parts (one watched child each), then the material fix and the clod takeover, then composes `p1_wrlv`.
   - **BF lint: OK.**
2. **[unified-za-w4town-cortondo-a01-spec.json](unified-za-w4town-cortondo-a01-spec.json)** (QA label `w4town-cortondo-a01`, plan [unified-za-w4town-cortondo-a01.json](unified-za-w4town-cortondo-a01.json)).
   - Start in the open field 90 units south of Cortondo's s+m footprint at (1421.18, 110.48, −1840.37). The town lies toward +z, and the walk-in has a max grade of 0.11.
3. **[unified-za-w4town-levincia-a01-spec.json](unified-za-w4town-levincia-a01-spec.json)** (QA label `w4town-levincia-a01`, plan [unified-za-w4town-levincia-a01.json](unified-za-w4town-levincia-a01.json)).
   - Start in the field 90 units off Levincia's north-west corner at (3940.32, 43.859, −2397.97). The town lies toward −45°, and the ground is flat (grade 0.001).

**Both walks:**
- **Run settings:** 18 captures, stop f16100, timeout 2,400 s. They use `W4Town_towns.py --run` (W4 area mount on `p1_wrlv` with hard-linked sealed assets, BU a03/W4C method), the `lumiose-open-01` private seed and `trace_reads`.
- **Inputs:** stand through the dawn reload, look 180° and back, one B (dash, as in w4-ws-edge), then 4 out-and-back legs (up/right/down/left, about 12 s each way). The arrival facing is not controlled, so one leg runs into the town.
- **BF lint:** the only problem is the not-yet-staged `p1_wrlv` manifest, which step 1 creates (same as W4C/W4T).

**Pass:**
- No loading tip, fade or area change while entering. `PLACENAME` stays `p1_wrlv`.
- `romfs-reads.log` shows `p1_nb<code>*` and `p1_n<code>*` read before the town edge.
- Buildings are visible from the field before arrival. There is no clod doubling at the edge.
- Walls, fences and buildings block.
- Animated lanterns, windows and signs are present, and there is no stall.
- The player walks the street and back out.

**Bisects if needed:**
- town stall: check the read log for the last `.tracn` and confirm its companions were read (the readback makes a missing one unlikely);
- clod overlap: `W4TOWN_CLOD=keep`;
- dither or helper sheets: `W4TOWN_MAT=keep` compares raw;
- collision budget: see §3.

## Open points

- **Local building lights** (`.trlgt`, 137 town references) are stripped. Windows and interiors show under the Z-A day light only. This is a W11/BC lighting follow-up. Z-A has `trinity_LightApplierComponent`, but the trlgt format and the part readback are unverified.
- **Particles** (chimney smoke, fountains) and **sounds** are not imported.
- **SV grid semantics.** SV measures band distance on a grid group; W4Town uses scene bounds + radius. This is equal or more generous, so a town is never late, at the cost of a few earlier loads.
- **Clod takeover** is built only after the clod layer is restaged `streamed`. Check the edge view in the walk runs.
- **Mesagoza exterior** (c01) is always partly loaded (resident: 109 blocks, 65 MB). Its s/m stream normally. The gates' CE transitions are unchanged.
- **Cabo Poco** (t01) now sits at the Poco start used by many existing runs. Their scenes will show the town once they mount a `p1_wrlv` that includes `town`.
- **NPCs:** 896 SV holders per town are in the inventory, ready for W24 placement rows.
- **Not verifiable statically:** native acceptance of promoted template roots and of the empty clod scene, the readback of large town parts, and frame cost in Levincia.
