# W4T · SV terrain look for Paldea cliffs, hills and mountains (Claude child, 2026-11-30)

*Static only: no game, native job, compiler, lock or commit. Game files were only read from the player's Violet and Z-A copies. Private output is in `private/claude2/w4t/` (census JSON, previews). Code: `W4T_terrain.py` (layer, checks, specs), `W4T_mtr.py` (pure-Python `.trmtr` reader), `W4T_fbw.py` (pure-Python `.trmsh`/`.trmbf` writer), `W4T_probe.py` and `W4T_za_census.py` (read-only probes), `W4T_preview.py` (offline previews). The shared-file change is additive: `W4V_layers.py` registers layer `w4t` (2 lines).*

User report: mountains, cliff faces and hills look like stretched grass. The frames were w6c-yng1-a05 f11300/f14200 and w6c-npc-proof-03 f09260/f11150. The overall colour cast is BC3's lighting issue and is not covered here.

## 1. How SV shades its terrain (Violet 4.0, all 100 Paldea tiles)

| Item | SV |
|---|---|
| Material | One `Terrain` shader row per tile (`ter_XX_YY.trmtr`). The options are identical on all 100 tiles: `ControlTextureNum One`, `UseArrayTexture True`, `EnableHoleMap True`, **`TriplanarLayerCount 0`, `EnableArrayTriplanarLayer False`**. `EnableLayerScroll` is on for 71 tiles and `EnableLayerFresnel` for 39. |
| Layers | 60 global layers: `global_color_layer_array` (60 × 256² BC7 sRGB), `global_normal_layer_array` (RG normal, A height; only 8 layers carry height) and `global_splatST_params` (row 0 is the repeat size: 5 units, and 6.25 for layer 59 seabed sand; row 1 holds the per-layer scroll/fresnel lanes x/y, index/255 in z and roughness in w). Per-tile `SplatSTnFar` vectors repeat the 5/6.25 scale. |
| Selection | `ter_XX_YY_splat_alpha` is 512² RGBA8: R/G are the two layer ids and B/A their weights (sum 255), at the heightfield texel pitch. Every texel has **2 layers**. Across 05_01, 04_02 and 05_06, the 3rd-and-later layer weight inside one mesh triangle averages 0.1–0.5 % and exceeds 25 % in 0.04–0.17 % of triangles. |
| UVs | World XZ / repeat size for every layer. With no triplanar layers, **SV's own terrain stretches on steep faces too.** |
| Steep faces | (a) **The splat chooses rock or moss layers.** On >50° texels the dominant layers are 35 (red-brown dirt) at Poco and 04_02 (56–81 %); 40/42 (brown and grey rock) on 03_04; 42/43 (grey rock) on 05_06; and 5/40 on the desert tiles 01_05/02_05. Grass layer 0 still holds 19–45 % of steep texels in the south. (b) **Separate cliff models cover most of them.** These are `ground_un_regionNN_cliff*`, `*_rock*` and `sea_cliff*` from the tile streaming scenes. Their collision shells cover 50–80 % of >50° texels on the southern tiles but only 18–27 % on 01_05, 02_05 and 05_06 (`W4T_probe.py --cliffs`). |
| Cliff materials | There are 280 cliff, rock and sea-cliff material files (Paldea + DLC, `W4T_probe.py --sv-cliffs` → `private/claude2/w4t/W4T-sv-cliff-shaders.json`) with 525 non-`Shadow` rows. Of these, 360 are `BGLayerDepthFade` (320) or `BGLayer` (40). Each has 2 layers: a rock wall (`ground_un_region00_cliff01_01_alb`) and a grass top (`cliff01_grass01_alb`) mixed by vertex colour, plus a detail normal (`UVScaleOffsetDetailNormal` 0.1–0.25), weather and `DepthFadeDistance` 0.2–0.5. 92 rows are `Standard`. |
| Normals | The per-tile `HeightNormalMap` (513² R10G10B10A2, alpha = hole). Its axes match the heightfield (correlation 0.85–0.98 per axis). It differs from central differences by a median of 1° but 28–64° at the 99th percentile on cliffs, so SV smooths the shading there. |
| Holes | The alpha of the normal map. Caves and canyons are separate models (W4C). |

**What W4's `GroundVertexBlend3MT` conversion drops.** It keeps the 2-layer splat pairs, the per-layer albedo, normal and height maps, and the 5-unit scale. It drops four things:
- SV's terrain normal map: it uses height differences instead.
- Layer scroll and fresnel: there is no Z-A parameter for them.
- The 3rd+ layer per triangle: this is negligible, as measured above.
- **SV's cliff models**: the frames' mount was the sealed `p1_wrld`. Its reads log contains no `ground_un_region*`, because W4V `detail` was not composed. That is the stretched grass in the frames.

The Paldea `detail` layer also keeps SV's `DepthFadeDistance` (0.2–0.5). W4D proved that Z-A draws that distance as dither stripes where the cliffs meet the ground.

## 2. Z-A equivalents (`W4T_za_census.py`: all 514 Z-A field model materials)

| Z-A shader (rows / models) | >2 layers | World/triplanar UV | Notes |
|---|---|---|---|
| `GroundVertexBlend3MT` (89 / 29: Lumiose `t1_g*`, `t1_ar30x`, Wild Zone `t4_0x_g01`, `t4_sp0x`) | **No.** `NumMaterialLayer` is always 2 in stock data. | It has an `EnableWorldXzUv` option, but stock never sets it True. It would also stretch on walls, since it is XZ. | Vertex-channel blend (R), height blend, `EnableDimensionHole`. W4 already uses it. |
| `Standard` (2,745 / 493) | 1–2 layers (`LayerMaskSource VertexColor`, `LayerBlendType Mix`) | none | This is the 1:1 fallback form for SV's `BGLayer*` cliff rows (option `W4T_CLIFF_MAT` could convert; not needed, see below). |
| `BGLayer` (8 / 3: sky, prism) | 2 + detail | none | Same family as SV's cliffs. |
| others: Shadow, Transparent, Decal, Water, BGTransparent, IkHologramOpaque, FresnelEffect, BuildingTilingColorAdjust, … | none | none | |

No Z-A shader has a triplanar or slope option, and none has more than 2 layers. Z-A's own cliffs and Wild Zone walls are modelled meshes on `Standard` and `GroundVertexBlend3MT` with authored UVs, which is the same approach as SV. Untested option values (3 layers, world-XZ UV) may have no compiled shader variant, so W4T uses none of them. Anti-stretching therefore has to be done in the mesh. `BGLayerDepthFade` is absent from Z-A's catalogue, but W4D's Kitakami frames proved that Z-A draws it. Its fade is the dither problem fixed below.

## 3. What W4T changes (layer `w4t`, `p1_wrld → p1_wrlv`)

- **Ground sub-meshes (1,600 `.trmsh` + 1,600 `.trmbf`; same paths, compose `replaces`).**
  - The pairing, splat weights, sealed `p1_tl_*` textures and sealed `.trmtr` rows are unchanged. The build checks that every pair exists in the sealed material.
  - **Vertex normals come from SV's HeightNormalMap.**
  - **Exposed faces at ≥ 45° get world projection.** Each triangle takes the ZY or XY plane by its normal. UVs are world units / 5, the same texel density as SV's flat ground. Tangents are dP/dU per plane.
  - Stretch drops from up to 45–290× texel area (99th percentile 12–188×) to at most 1.98× (99th percentile 1.3–1.8×) on 05_01, 04_02, 05_06, 01_02 and 04_04.
  - SV's hole cut is applied with W4C's rule. It drops the same triangles: 2,508 on 01_02 and 19,282 on 05_06, as in W4C. Fully holed sub-meshes keep one degenerate triangle.
  - **Writer: pure Python** (`W4T_fbw.py`), no flatc. Parity check (`--parity`): with W4's settings it reproduces the sealed vertex and index buffers **bit for bit** on 48 sub-meshes of 05_02, 04_02 and 05_06. The mesh tables match except for a 1-ulp clip-sphere float on 3 of them.
  - Peak 23.1k vertices per sub-mesh, under the 16-bit limit. About 3 s and 20 MB per tile, about 2 GB in total.
- **SV cliff/rock materials (`_cliff` part).** Every `.trmtr` staged by W4V `detail` that has `EnableDepthFade` or camera-fade helper rows goes through `W4D_fixes.render_fix`, which W4D proved in the Kitakami runs. The models keep their own SV rock materials, with `DepthFadeDistance` 0.02 instead of dither stripes and helper rows made invisible. This needs W4D's flatc round trip, so it runs in the slot job only. `W4T_CLIFF_MAT=keep` turns it off.
- **Compose order `…,detail,wmat,w4t,w4c`.** The first replacing layer wins, so W4T's ground buffers replace W4C's splice of the same files; the hole cut is identical. W4C's collision, xl/xxl render and helper materials are unchanged.
- **Knobs:**
  - `W4T_PROJ=y`: SV's exact XZ-only UVs, i.e. 1:1 SV including its stretch.
  - `W4T_SLOPE`
  - `W4T_NORMALS=height`
  - `W4T_CLIFF_MAT=keep`

**Not changed (and why).**
- The two-layer pairing: the measured loss is ≤0.5 %, so no multi-pass blending is needed.
- Layer scroll and fresnel: Z-A has no parameter.
- Any slope-based rock override: SV doesn't do one. Its steep layers come from the splat and are kept 1:1.
- The far LOD tiles: they are seen from far away, and CC/W4L own them.
- Grass clutter on flat ground: W4V `grass`.
- The lighting tint: BC3.

## 4. Offline previews (software render from Violet data, not game frames)

`private/claude2/w4t/preview/W4T-prev-{poco,south,desert}.png` show three panels with the same camera and neutral light:
1. W4 now (the sealed `p1_wrld`, as in the frames)
2. SV (Violet's own data)
3. W4T

SV's cliff models are drawn from their collision shells, using the family's own SV albedo projected in world space. This is a stand-in for their real UVs and vertex masks.

| Spot | W4 now | SV | W4T | Verdict |
|---|---|---|---|---|
| **Cabo Poco cliff** (05_01, target (2581.5, 67.3, −900.9)) | A vertically smeared red-brown wall | SV rock cliff models cover the whole face | Same as SV | Pass (static). The fix here is composing `detail` plus the depth-fade fix. |
| **South Province hills** (04_02, (2114.7, 147.9, −1360.8)) | A streaky dirt band | Layer-35 dirt band, which SV leaves uncovered | Same band at true scale, with smoother SV normals | Pass (static); the difference is subtle. |
| **Asado-side desert face** (02_05, (1350.1, 224.8, −2566.9), 85°) | A grass smear (the user's look) | **The same smear: SV's splat puts grass layer 5 here and no SV model covers it** | Grass at true scale, no streaks | Pass (static). A projection seam is visible between the two wall planes. |

Where an SV cliff model exists, W4T matches SV 1:1. Where SV itself leaves a steep heightfield face uncovered, SV's renderer also stretches, so a strict 1:1 copy would keep the smear. W4T shows SV's layer unstretched there (`W4T_PROJ=y` reverts to exact SV).

**Not verifiable here:**
- A real SV screenshot: Violet can't be launched.
- Visual-only SV models without collision: the coverage numbers above count only collision shells.
- Z-A's handling of the projection seams.

## 5. Run order (lead slot; hidden, muted, private save copies, ordinary lock)

1. **`unified-za-w4t-wrld-st01-spec.json`** (`paldea-unified-za-w4t-wrld-st01`).
   - Slot job, 3,600 s, heavy (about 2 GB of D: writes) and resumable per tile; rerun the same spec if it times out.
   - It runs `W4V_layers.py --stage-apply p1_wrld lod,water,clod,detail,wmat,w4t,w4c` with `W4V_DETAIL_COL=none`. Add `,grass` if wanted.
   - Lint: OK.
2. **`unified-za-w4t-terrain-a01-spec.json`** (`paldea-unified-za-w4t-terrain-a01`), plan `W4T_native_plan.json`.
   - Three legs, each at stop 10900 with 6 captures, 18 in total. Labels: `w4t-poco-cliff-a01` (start 2565.228, 28.316, −883.258), `w4t-south-hills-a01` (2107.333, 139.188, −1363.919) and `w4t-desert-face-a01` (1342.281, 200.208, −2565.207).
   - Each leg stands through the dawn reload, pans 360°, walks toward the face and back, and pans at the face.
   - The W4 area mount uses hard-linked sealed assets.
   - Spec lint: OK. `--lint` reports only the not-yet-staged `p1_wrlv` manifest, which step 1 creates.
3. **Pass criteria:**
   - no stretched-grass walls;
   - cliffs are SV rock models, or SV layers at true scale;
   - no dither stripes where the cliffs meet the ground;
   - shading follows SV's terrain normals.
4. **Compare** each leg with the matching preview.
5. **Bisects if needed:**
   - `W4T_PROJ=y` gives the exact SV UVs.
   - `W4T_CLIFF_MAT=keep` keeps the raw SV fade.
   - `W4T_NORMALS=height`.
