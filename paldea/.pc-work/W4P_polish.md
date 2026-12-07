# W4P: Paldea visual polish triage of fk-ter (Claude child, 2026-12-01)

This was static work only. I didn't launch the game, take the lock, use a compiler or commit anything. I read:
- the QA dirs `unified-za-qa/fk-poco`, `fk-hill` and `fk-sand` (frames, `romfs-reads.log`, `game.log`, the mounted `violet-station-assets` romfs);
- the W4T, W4V, CC, BT and EM notes;
- the W4T offline previews (`private/claude2/w4t/preview/W4T-prev-*.png`).

No private SV screenshot exists for these spots. The only SV references are those offline previews, rendered from Violet's own data.

New files:
- `.pc-work/W4P_polish.py` (probes and specs);
- `fp-ter.json` and `fp-ter-spec.json`;
- `fb-ter.json` and `fb-ter-spec.json`;
- `D:/Games/Paldea/temp/w4p-ready.txt`.

Both plans pass `W4T_terrain.lint` and `BF_spec_lint.py` (OK). I changed no defaults and no pinned or sealed files.

## Verdicts, ranked by visual impact

| # | Issue | Verdict | Confidence |
|---|---|---|---|
| 1 | Far water: flat plane with a hard edge | **Cause found.** Far tiles' water is drawn through the CombineLOD path (`W4V_WATER_LOD=combine`, the default that st02 used). | High |
| 2 | Green lines on the SV rock (fk-poco f09950), and the green wall in f10250 | **A green surface behind the rock pokes through it.** The rock model itself is fine. The green surface is either W4T/GB ground drawing the wrong layer of a pair, or a clod proxy drawn over full detail. fb-poco tells which. | Medium |
| 3 | fk-hill: camera inside flat polygons | **Not resolved statically.** Five candidates are ruled out (below). It has the same signature as `w4c-cave-0102-a01`. A bisect leg is written. | Low |
| 4 | Teal cast | **Lighting, not terrain.** fk-ter mounted no BC light profile: there are zero `light/` reads. The fix is BC4/BC5 (DO/DQ lane). | High |
| 5 | Square dark region on the grass (fk-poco) | **A cast shadow from a coarse caster**, not a tile seam. The prime suspect is SV clod `clod_model_077`, which has `CastShadow 1`. | Medium |
| 6 | fk-sand | **Not reviewable.** The "Switching Pokémon" tutorial modal covers all 6 frames. | High |

### 1. Far water (fk-poco f09950 and f10250)

- **What loads.** The reads show full water models (`p1_wrld_wn*`) for the 4 loaded tiles only (04_01, 04_02, 05_01 and 05_02). All 97 far models (`p1_wrld_wf*`, CombineLOD entities in the tile blocks) and the resident `p1_wrld_wocean` are read too.
- **No data difference.** Near, far and ocean use byte-identical material rows: `Water`, the same 7/6/2 rows, same textures, flow and foam maps, `EnableHorizonFog`. They also share the same vertex layout (`POSITION f32x3, NORMAL/TANGENT f16x4, TEXCOORD f32x2, COLOR`). The UVs are float32, so there is no precision loss.
- **So the only difference is the entity path.** Ocean and near water are ModelComponent carriers. Far tiles are `trinity_CombineLODEntity`.
- **How the frame reads.** It shows three bands, which match those three paths:
  - textured near water with waves (near tiles);
  - flat untextured teal (CombineLOD far tiles, with no wave, flow or fog response);
  - a pale band at the horizon (the resident ocean, which gets horizon fog).
- **The hard step** is the 500-unit tile corner where the CombineLOD tiles meet the ocean piece. This also suggests that Z-A draws CombineLOD models through a simplified path, which matters for issues 2, 3 and 5.
- **Fix:** `W4V_WATER_LOD=resident` (SV's own way: every tile's full water model is always loaded). This is a mode that already exists. `fk-all-st-spec.json` (queued) already sets it.
- **Check:** `fp-poco` after fk-all-st. Pass = waves and flow continue to the horizon, with no tile-corner step.

### 2. Green lines and the green wall on the Poco cliff

**Evidence:**
- **The lines (f09950 crop).** They are meandering intersection curves with broken, dither-like edges. Their mean colour is (33, 105, 72), which equals the lit grass in the same frame (43, 123, 99). They are not wireframe (not straight, not along mesh edges), not emissive (the colour equals lit grass), and not decals.
- **f10250.** The same cliff dissolves in a regular screen-space dither, which is Z-A's camera-occluder fade. Behind it is a fully green, grass-textured wall.
- **What W4T's ground should draw there.** Tile 05_01 steep faces (>50°) are 20,071 triangles. By the stored weights, 16,740 of them show layer 35 and only 3,049 show layer 0. The pairs are (35,35) 10,078, (0,35) 6,706 and (35,58) 1,194.
- **Layer 35 is correct on disk.** Its staged `p1_tl_35_alb` mean is (133, 91, 71), red-brown, identical to Violet's array (137, 94, 73). Layer 0 is (44, 120, 57).
- **What SV shows.** In the W4T preview, these faces show red-brown layer 35 under SV's grey rock. So in SV, any heightfield poking through is red-brown on brown rock and stays invisible.

**Conclusion.** A grass-coloured surface sits where SV has layer-35 dirt. There are two candidates:
- **(a) The pair weight is drawn inverted** for mixed pairs: `GroundVertexBlend3MT` reads vertex R as the first layer's weight. Then (0,35) faces show grass. BT records W4 writing "second layer's weight in R", but no run has verified this on a known two-colour spot.
- **(b) A coarse SV clod is drawn over full detail.** `p1_wrld_clod_model_077` (bbox x 2576–3040, z −1200…−900, y 28–116) lies 19.8 units from the start, and its 512² bake includes the cliff's grass tops.

**Bisect:**
- `fb-poco` mounts the sealed p1_wrld, with GB ground using the same weights and **no** clod or detail layers. If its steep bank is red-brown, (a) is false and the clod is the cause.
- If the bank is green, flip the weight. That would be a new W4_ground_blend revision; it is not written, because it needs this evidence first.

**Also a cause of the f10250 look.** The fk-poco start was against an SV rock shell: a shell face 0.17 units away and a roof at 0.46 (`W4P_polish.py --probe`). The camera then sat in the rock, and Z-A dithered the whole model. The new starts are shell-clear.

**Gameplay note.** st02, and also fk-all-st, stage W4V detail with `W4V_DETAIL_COL=none`, so SV cliffs have no collision. The player can walk into rock, as in cliff-a02 and ER-a03 ("camera in rock"). The final stack needs `za` detail collision within the collider budget.

### 3. fk-hill: camera inside flat geometry (all 6 frames)

- **What the frames show.**
  - Every frame is enclosed and the avatar is never visible.
  - The patches are **exactly constant**, with per-channel std 0.0 over 60×60 px: (45, 81, 112), (177, 87, 69), (23, 39, 55) and (43, 7, 43).
  - So these are one texel and one lighting value per face. That fits magnified or degenerate-UV geometry, not distant LOD.
  - It is the same "red/blue slabs, black slivers, avatar hidden" signature that EM logged for `w4c-cave-0102-a01`.
- **Ruled out statically:**
  - **The CC LOD tile 0402.** It is textured, its surface is within −3.6…+4.9 units of the true ground near the start, and ray tests show it does not enclose the start or camera.
  - **Clod `05c` (`04_02 clod003_far_cliff`).** Its bbox contains the start, but it is an open shell with no roof.
  - **SV cliff and rock shells.** There is no roof and no face within 1.5 units of the player or of a 5-unit camera ring.
  - **Missing textures.** None are missing for `region12_cliff30`, `region12_rock01` or `region00_cliff13`.
  - **SV holes.** There are none within 20 texels of the start.
- **The player is at the intended spot.** The waypoint distances (2674 here, 3103 at Poco) match the intended spots, and no Lumiose or respawn reads follow.
- **Next step:**
  - `fb-hill` (sealed p1_wrld, same start) separates base world from W4V/W4T layers.
  - `fp-hill` reruns it on the post-fk-all-st stack.
  - If only fp-hill encloses, bisect the layers (detail → clod → w4t) with the existing `W4V_layers` stage knobs.

### 4. Teal tint

- **No light profile was mounted.** fk-poco and fk-hill have no `light/` reads. fk-ter ran Z-A's stock world light.
- **Measured.** fk-poco lit grass is (43, 123, 99) at f09950 and (9, 103, 63) at f10250. Its shade is (6, 47, 32), the same as BT's `w4v-gnd-ctl` upper slope (6.2, 45.8, 30.3). DO's Violet daytime target is about (104, 178, 110).
- **Not the textures.** BT showed that a neutral grey ground turns blue on screen (blue/red ratio 1.48–1.88). So the cast is the lighting and grade. Layer albedos are verified correct (issue 2).
- **Fix lane:** BC4/BC5 (DO/DQ). Don't change textures.
- **What I didn't do:** I didn't add a BC5 mount to the fp legs, because the BC gate composition is the lead's to choose. Judge teal only in runs that mount BC5.

### 5. Square dark region (fk-poco f09950 and f10250)

- **It's a shadow, not a seam.** Inside the region the grass texture is still there at 0.46× brightness, and its contrast falls by the same ratio (std 6.2 → 2.4). That is a cast shadow, not a different mesh, LOD or tile seam.
- **The caster is coarse.** The edges are long straight lines.
- **Which materials cast shadows in the mount:**
  - **241 SV clod rows have `CastShadow 1`.** These are Violet's own values: `W4V_clod` copies them.
  - SV cliffs' 22 `Shadow` proxy rows also cast.
  - Ground, LOD and water rows have `CastShadow 0`.
- **Why the clod is the suspect.** In SV, clods exist only beyond full-detail range, outside the near shadow cascades. In Z-A, a clod whose CombineLOD stays drawn, or that still renders into the shadow map, throws its coarse silhouette next to the player. `clod_model_077` is the suspect.
- **Fix (proposed, needs a writer):** clod rows `CastShadow 0`. That is 1:1 with what SV shows near the player. It needs a `.trmtr` rewrite, which is a flatbuffer round trip like `W4D_fixes.render_fix`, so it belongs in a lead slot stage. I didn't write it here.
- **Test first:** `fb-poco` has no clods. If the square is gone there and present in `fp-poco`, apply the fix.

### 6. fk-sand

- **The modal.** f09200–f10550 all show the "Switching Pokémon" tutorial. The 32 vs 15 `btl`/`battle` reads are only `objects_un_pl01_battlecourt*` scenery, so this is no battle. The modal blocks all input, so nothing visual was captured.
- **Fix in fp/fb:** two A taps at f9060 and f9120, before the first capture.
- **The start:** fk-sand's start is shell-clear.

## What was written (new; defaults unchanged)

- **`W4P_polish.py`:**
  - `--probe`: the fk-ter starts tested against SV shells.
  - `--specs`: writes both plans.
  - `--check`: runs the W4T lint.
  - The start rule is `W4T_terrain.leg_start` plus SV-shell clearance:
    - the player column must have no shell roof within 8 units and no face within 1.5 units;
    - the same holds for a camera ring at radius 5, +2.2 (face limit 0.8);
    - it searches angles 0, ±30 and ±60°, and prefers ground below the target height.
- **Starts:**
  - fp/fb-poco is (2563.1, 59.1, −818.9). The fk start was rejected.
  - Hill and sand keep their fk starts, which are clear.
- **`fp-ter-spec.json`** (label `fp-ter`): three legs `fp-poco`, `fp-hill` and `fp-sand` on `p1_wrlv`, run **after** `fk-all-st`. 18 captures, stop 10900.
- **`fb-ter-spec.json`** (label `fb-ter`): the same legs on the sealed `p1_wrld`, as a bisect with no restage.
- **Ready list:** `D:/Games/Paldea/temp/w4p-ready.txt`.

## Open, needs native evidence

- Issue 2: the pair-weight convention versus the clod overdraw.
- Issue 3: the fk-hill enclosure source.
- Whether a Z-A CombineLOD hides while its block's group is loaded. That is W4_streaming's open point, and issues 1, 2 and 5 all hinge on it.

# W4P2: polish follow-ups (Claude child, 2026-12-01)

This was static work only. I didn't launch the game, take the lock, run a compiler or flatc, or commit anything. No pinned or sealed files were touched. The D: writes are two hard-link fixtures (`claude2/w4t2/p1_vga1-w4t2cxp` and `-cxl`, 136 KB of patched bytes each), the FO reports `temp/w4p2-fo-*.json` and `temp/w4p2-ready.txt`.

## 1. Flat, untextured surfaces (fk-hill f09950, fk-gym f14400, w4c-cave-0102-a01)

**It is not a material, shader or texture failure.**
- `FO_refcheck --qa` reports **0 strict misses** for fk-hill, fk-gym and the cave run. Every model, mesh, material and texture reference resolves.
- I compared the shader families of every `.trmtr` each run read. The bad runs use the same families as the working fk-poco (`BGLayerDepthFade`, `Standard`, `GroundVertexBlend3MT`, `Shadow`, …). There are no helper or fade rows: no `fade_*_mat`, `_covermesh` or `BGTransparent` shells.
- The textures of the suspect models (`tr_share_tex` and the `p1_wrld_ctx` clod bakes) are all read.
- The region12 cliff rows (bad runs) and the region00 rows (Poco, good) have identical options and texture slots.

**The three runs share one signature.**
- They show the same flat palette: orange (175, 80, 63) in all three, plus steel-blue and purple.
- The avatar is never visible.
- The cave's orange slabs carry depth-fade stripes, so they are SV `BGLayerDepthFade` cliff rows seen at contact range.
- fk-gym is split exactly at the screen centre from f08900 to f15150. The camera sits in the plane of a wall through the player.
- So the camera is inside or against SV geometry, not looking at a broken material.

**Leading cause: Z-A keeps SV detail models at `_lod2`.**
- For multi-LOD SV models, the runs read almost only the `_lod2` meshes:

  | Run | lod0 | lod1 | lod2 |
  |---|---|---|---|
  | fk-hill | 19 | 28 | 83 |
  | cave | 9 | 12 | 52 |
  | fk-poco | 23 | 34 | 103 |

  The lod0 files read are mostly single-mesh models.
- `region12_cliff30_01_lod2` spans 247 × 224 units with **318 triangles**.
- Near the player, these coarse hulls are giant flat facets that enclose the camera, and their texels are magnified.
- Poco's region00 pieces are about 9 units across, so lod2 looks acceptable there. Hill, cave and Cortondo use the large region12 and c01 cliffs.
- The LOD tables are stock-shaped: `Custom`, entries {0, 1, 2}, the same as Z-A's own `t1_ar*` models. So the trigger is Z-A's switch, which these placements never cross. Its cause is still open.
- **Fix (opt-in): pin every LOD entry to mesh 0.** This is SV's full-detail look near the player. The cost is more triangles at distance.

**Secondary candidate.** There may be no collision under the camera at small SV rocks (see 4).

## 2. Green lines on SV rock (fk-poco f09950)

There are two contributors, and both fixes are written:
- **The lod2 hull itself.** A simplified rock hull lets the grass heightfield poke through. Fixed by the LOD pin.
- **Leftover depth-fade dither.** The rows already carry W4D's `DepthFadeDistance` 0.02, but that still dithers where rock and ground actually intersect. The meandering curves with broken edges are exactly that band. `W4T_CLIFF_FADE=min` sets 1e-4 on depth-fade rows (not Water).

`w4p2-pocol` (LOD pin only) separates the two fixes.

## 3. Square dark shadow

`W4T_CLOD_SHADOW=off` sets `CastShadow` to 0 on all **241** SV clod rows, including `clod_model_077`. SV's own cliff `shadow_mesh` rows keep casting.

## 4. SV cliff collision (correction to W4P)

`W4V_DETAIL_COL=none` is by design: **W4C collides** ("detail draws, W4C collides"). W4C's layer holds 18,483 colliders.

The real gaps are:
- the `s` band (small rocks such as `region12_rock01`), dropped by `W4C_COL_BANDS=m,l,xl,xxl` for the 18,000 window;
- four W4C tiles that failed with `composed_scene_source_batch_limit` and have no W4C at all: **04_00, 04_03, 09_08 and 08_09**. Retrying them is a heavy W4C slot build, so I didn't run it.

The option `w4p2-col-st` adds `W4C_COL_BANDS=s,m,l,xl,xxl` with `W4TOWN_COL_BANDS=resident,m,l,xl`. Compose's window check refuses the stage if it goes over 18,000. It keeps `W4_SRT_VERSION=2` and `W4T_IDX=keep` (W4X).

## Written (defaults unchanged)

- **`W4P2_fixes.py`:** pure-Python in-place FlatBuffer scalar patches (`lod_pin`, `no_cast_shadow`, `fade_min`).
  - Same byte length, and each patch is verified by re-reading the file and checking that it changed only the target field.
  - The patches are idempotent.
  - `--self-test`, `--stage cxp|cxl`, `--specs`.
- **`W4T_terrain.py`:** three opt-in knobs served by the `_cliff` part through `replaces`: `W4T_CLIFF_LOD=keep|pin`, `W4T_CLIFF_FADE=keep|min` and `W4T_CLOD_SHADOW=keep|off`.
  - With all three set to `keep`, the cache key and the bytes are those of st02.
  - The W4T self-test passes.
  - An in-memory dry run on the staged layers patched 734 models, 605 materials and 241 clods.
- **Runners:** `W4P2_poco.py` (er-poco-cliffs-a04 route), `W4P2_ter.py` (refuses unless p1_wrlv carries the w4p2 mode) and `W4P2_gym.py` (DU stage `doors-w4p2`, label `w4p2-gym`).
- **Generator:** `W4P2_specs.py`.

**Specs, in `temp/w4p2-ready.txt` order.** All pass `BF_spec_lint --deep`. W4T lint and `W4P2_poco --check` are OK.

| # | Spec | Kind | Stop frame |
|---|---|---|---|
| 1 | `w4p2-poco` | fixture cxp | 14800 |
| 2 | `w4p2-pocol` | fixture cxl, bisect | 14800 |
| 3 | `w4p2-st` | STAGE: fk-all-st stack + the 3 knobs. Restore with fk-all-st afterwards. | — |
| 4 | `w4p2-ter` | `w4p2-tpoco`, `w4p2-thill`, `w4p2-tsand` | 10900 |
| 5 | `w4p2-gym-st` | STAGE: DU doors-w4p2 | — |
| 6 | `w4p2-gym` | fk-gym route | 15300 |
| opt | `w4p2-col-st` | STAGE: collision option | — |

**Pass criteria:**
- the avatar is visible, with no giant flat polygons and no screen-centre split;
- no green lines on the Poco rock;
- no square shadow on the grass;
- the gym walls are textured.

## FX four-tile W4C recovery

The source layer contains 96 part receipts. The W4C census records zero hole texels on 04_00, 04_03, 09_08 and 08_09. The private all-band index also records zero collider placements and triangles on each. W4C now omits the part scene when donor extraction yields zero render blocks and zero collider payloads. Passing zero donors to the composer triggers the reported batch error.

The deep-linted fx-st-spec.json builds only those four receipts in a new hard-linked w4c-fx1 layer and refuses unexpected asset output. No slot run occurred. There is no indexed SV cliff on these tiles for a native collision confirmation.
