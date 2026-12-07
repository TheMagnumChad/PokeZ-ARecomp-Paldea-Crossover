# W4T2 · SV cliffs at the BW4 Poco viewpoint (Claude child, 2026-11-30)

*Static only: no game, native job, compiler, flatc, lock or commit. Game-derived output is under `D:/…/private/claude2/w4t2/` only. Code: `W4T2_cliffs.py` (generator, `--check`, `--stage`, `--specs`) and `W4T2_run.py` (lead runner, BW4 pattern). Nothing existing was edited.*

## 1. Why the BW4 wall is stretched grass

`bw-grey-on-04` and `bw-violet-on-04` f10400 stand at (2545, 80.9, −925) on tile 05_01 and look along a 7–10 m heightfield step. Read-only probes of Violet's data there (`W4T_probe.cliffs` + W4C model index) show the following:

| Item | Measured at the viewpoint |
|---|---|
| Terrain | Plateau at h 87 and flat ground at h 76–79. The step between them is **one or two texels wide** (0.98 m texel), at 55–85°. |
| SV splat on the step | Layer 35 (red-brown dirt) at full weight on the steep texels. Grass layer 0 is on the texels above and below. Within 20 m, 150 of 181 cells at ≥35° are layer 35. |
| SV cover | **99.4 %** of ≥35° cells within 20 m sit inside SV rock-cliff model shells (82 % within 40 m). Of the model triangles within 60 m, 19.9k belong to tile **04_01**'s large cliff meshes, which overhang the tile edge. The other 2.7k are 05_01's. |
| SV shader | As W4T found, `Terrain` uses `TriplanarLayerCount 0` and world-XZ UVs. **SV doesn't triplanar-map either.** It hides these steps under `ground_un_region00_cliff*`/`ground_un_rock0N_red` models (`BGLayerDepthFade`, rock albedo plus a grass top mixed by vertex colour, with a detail normal). |

The BT/BW fixtures `p1_vga1` and `p1_vgb1` hold only W4's `GroundVertexBlend3MT` ground. That ground is byte-identical to the sealed `p1_wrld` ground and has **no cliff models**. This combination produces the wall in the frames, for three reasons:
1. **Planar UVs.** World XZ / 5 on a face that rises 8 m over about 1 m of XZ gives the long diagonal streaks.
2. **Vertex splat on a one-texel wall.** W4 averages the four adjacent splat cells at each vertex. The top and bottom vertices of the step are mostly grass, so the dirt-35 texel shrinks to a smear and the wall reads as grass, which is green in Violet.
3. **No SV rock models.** In SV the face is rock. Here nothing covers it.

The shader is not the cause, and neither is a missing weight map: the weights are SV's own. The splat is not missing a rock layer either: the layer is there, but SV never relies on it to render this face.

## 2. Z-A-native way to match SV

W4T's census of all 514 Z-A field materials found **no Z-A shader with triplanar or slope blending**. `GroundVertexBlend3MT` has 2 layers and an XZ-only `EnableWorldXzUv`. Z-A's Wild Zone cliffs work the way SV's do: authored meshes on `Standard`/`GroundVertexBlend3MT`. The closest native reproduction is therefore SV's own method:
- **SV cliff/rock models, rendered as SV authored them.** W4D proved in the Kitakami runs that Z-A draws SV `BGLayer`/`BGLayerDepthFade` rows. The only defect was that the depth fade showed as dither stripes. W4T's staged `_cliff` part already holds the W4D-fixed copies of these materials: fade 0.02, helper rows hidden.
- **Unstretched heightfield where SV leaves faces bare.** W4T's box projection is used only on faces ≥45°, with world units / 5 so the texel density matches SV's flat ground. It also brings SV's HeightNormalMap normals and the hole cut. These ground buffers are already staged for all 100 tiles (`p1_wrld/w4v/w4t/parts`).
- I rejected feeding SV rock textures and weight maps into a Z-A slope shader, because no such shader variant exists. Using untested option values (3 layers, world UV) risks a missing compiled variant and still would not match SV, which shows modelled rock here, not a rock layer.

## 3. What W4T2 builds (data generator; default behaviour unchanged)

`W4T2_cliffs.py` builds **new** one-tile fixtures from a sealed BT fixture, without touching it:

| Fixture | Contents | New bytes |
|---|---|---|
| `p1_vga1-w4t2g` | `p1_vga1` plus W4T's 32 staged 05_01 ground files (`.trmsh`/`.trmbf`, same paths). The sealed materials are unchanged. | 18.4 MB |
| `p1_vga1-w4t2c` | `w4t2g` plus **43 SV cliff/rock/cliff-grass objects**: 17 from 05_01 and 26 from 04_01's detail parts, appended to the area root scene (945 → 988 objects, pure-Python `W4_scene_write`, round-trip checked). It adds 339 model, instance and texture files (6.8 MB), with **26 W4D-fixed cliff materials** taken from W4T `_cliff`. | 26.3 MB |

- **Area id, registry and route stay `p1_vga1`.** Only the staging folder differs, and `W4T2_run.py` mounts it.
- **Unchanged files are hard links.** They are SHA-checked at mount.
- **`--check` builds all four variants in memory**, Violet and grey for both g and c, and asserts these invariants:
  - the base ground equals `p1_wrld`'s ground, so W4T's layer-pair check carries over;
  - the W4T mode is `box`/`sv`;
  - every cliff closure file is staged;
  - no raw SV fade row is left without a W4D fix;
  - shared paths are byte-identical;
  - there is no overlap with the Z-A catalogue.
- **Cave models (`ground_un_area*_cave*`) are excluded.** Caves belong to W4C.
- **Staged:** `violet/c` and `violet/g`. Grey can be staged with `--stage grey/c`, but its cliff models keep SV albedo.

## 4. Native spec (not queued)

`W4T2_poco-cliff-a01-spec.json` runs plan `W4T2_poco-cliff-a01.json` with label `w4t2-poco-cliff-a01`. Lint: OK. `W4T2_run.py --check`: OK.
- **Run setup:** host mh-08, env_bc_wrld4, BC observer, fixed clock and seed `lumiose-open-01`, all exactly as in BW4.
- **Route:** BW4's replay to the f10400 cliff, then:
  1. face the wall (10700);
  2. look up it (11000);
  3. turn 180° to the level ground (11700);
  4. walk across it (12200, 12500);
  5. pan back to view the cliff from a distance (13000, 13500, 14100, 14500).
- **Captures and stop:** 15 captures; stop at 14800; timeout 1500 s.
- **Evidence:** `w4t2-evidence.json` records the profile read, how many W4T ground buffers and cliff files the game read, and f10400 patch means.

**Pass criteria:**
- the f10400 wall is red-brown SV rock (cliff models), not streaked grass;
- there are no dither stripes where the cliffs meet the ground;
- the level ground is unchanged from BW4 f9060/f10400;
- nothing floats. The fixture has no 04_01 ground, so any 04_01 rock seen beyond the tile edge from a distance is a fixture artefact.

**Bisect, if c faults or looks wrong:**
- `W4T2_poco-ground-a01.json` (`w4t2-poco-ground-a01`, ground only) is pre-staged; a spec can be written on request.
- Note for EL: the failed `w4t-poco-cliff-a01` leg's last read was `field_graphic/p1/m29d/a_sch_studio01.trmbf`, a W4T-rewritten ground buffer. The `w4t2g` leg runs those same buffers on the known-good `p1_vga1` fixture, without W4C, so it isolates W4T's writer from the W4C hypothesis.

## Not verified

- No game frame of W4T2 exists yet.
- Object transforms are assumed to be world-space in both the `p1_wrld` detail parts and `p1_vga1`. The two share byte-identical ground, and the root objects carry absolute paths, but in-game placement is unproven.
- SV models without collision are not counted in the coverage figure.
