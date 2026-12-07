# ID: Poco cliff and colour-grade causes (Claude child, 2026-12-01)

The input was `private/w4p2-poco-review.png`, which shows the w4p2-poco3, w4p2-pocol and w4p2-gym frames. This was static work only. I didn't launch the game, take the lock, run a compiler or flatc, or commit anything. No sealed stage was touched.

## 1. Cliff faces: smeared, low-res and red-banded rock (poco3); distorted rock (pocol)

**The conversion is not the cause.** I compared the mounted `ground_un_region00_cliff51_01` with the player's Violet originals. The SV originals came from the fixture romfs through `W9_archive.Game`.

| File | Mounted vs SV |
|---|---|
| `.trmsh`, `.trmbf` (vertex layout, UV0/UV1, vertex colour, tangents) | byte-identical |
| `_ao`, `_dtl_msk`, `cliff01_01_alb/nrm`, `grass01_alb`, `detail01_nrm` `.bntx` | byte-identical |
| `.trmdl` | differs only by the W4P2 LOD pin |
| `.trmtr` | differs only in `DepthFadeDistance`: 0.2 → 1e-4 in poco3, 0.02 in pocol. Texture slots 0–8, the 9 samplers, `UVIndexAO 1`, `UVIndexDetailMask 1` and `UVScaleOffset*` are all SV's. |

So UV, tangent, swizzle and mip errors are ruled out. The formats are also SV's own and correct:
- albedo: BC7 sRGB;
- normals: BC5, mean (128, 127, 0), so they are not being read as albedo;
- AO: BC4 with component select R,R,R;
- detail mask: BC7.

**The "red" is partly authentic.** The rock albedo `cliff01_01_alb` really is red-brown, with a mean of sRGB (137, 94, 73). It is 256², the same as SV's. The grass top layer is (45, 123, 59). These are mixed by vertex colour.

**The real cause is that Z-A draws SV's depth fade as a screen-door dither.** The evidence:
- A full-resolution crop of poco3 f10800 shows a regular stipple over the whole rock face. Horizontal green bands show through it.
- In pocol f10800 (DepthFadeDistance 0.02), the same rock is dithered almost completely away, **even where only open sky is behind it**. A soft-depth fade can't do that. The shader's depth-difference term is evidently not in SV's units, which fits a reversed-Z or non-linear depth comparison.
- Behind the dithered rock is W4's grass heightfield, the smooth green "wall". In SV this sits hidden inside the rock.
- With 1e-4 (poco3) the rock is mostly opaque but still stippled. The stipple, combined with TAA, reads as smear and low resolution. The heightfield showing through the holes reads as the green and red banding.
- `DepthFadeDistance` therefore only scales the defect; it doesn't remove it.
- W4T's catalogue records that `BGLayerDepthFade` is absent from stock Z-A materials. Stock `BGLayer` exists, but only with a texture layer mask, so it is not a drop-in replacement.

**Fix: fixture `p1_vga1-w4t2cxn`.** It is the cx base plus `lod_pin` plus `fade_off` (`EnableDepthFade True → False`) on 27 rows in 26 files, with Water excluded.
- The patch is pure Python, in place and the same length. It re-points the option's value offset to an existing forward `"False"` string in the same file.
- It is re-read and verified: only `s:EnableDepthFade` changes. It is idempotent.
- The shader stays `BGLayerDepthFade`, so it uses the same permutation family with depth fade off. This is W4D's planned but never-run `off` bisect.
- **Risk:** if Z-A has no compiled no-fade permutation, the rock will not draw correctly. In that case fall back to cxp and consider a `Standard` 2-layer VertexColor conversion, which drops the detail normal.

## 2. Colour grade: flat cyan-teal grass, purple-haze sky, flat light

The A/B already on disk isolates this. ft-er-on and ft-er-off use the same route, and the f12600 frames are matched views:

| Run | Sky (upper patch) | Near grass |
|---|---|---|
| ft-er-off (no BC profile: Z-A master) | (190, 219, 212), pale day | (23, 103, 71), dark but saturated green |
| ft-er-on (BC5 `env_bc_wrld5`) | (147, 156, 186), lavender | (76, 141, 119), cyan-teal |
| w4p2-poco3 (BC5) | (147, 156, 187) | (76, 142, 119), identical to ft-er-on |

The violet target from DO is a sky of about (43, 166, 235) and grass of about (104, 178, 110).

**The BC5 profile causes the veil.** It adds a nearly uniform additive lift of about (+53, +38, +48) to dark grass. Grass albedo has a low blue value (B/G 0.48), but on screen B/G is 0.84. An ambient change scales with albedo, so it can't produce that. A tone-curve or toe lift, or a sky-coloured veil, can.

**Prime suspect: BC4's post rows.** BC5 inherits them, and they put Violet's grade into Z-A's post chain, which uses different curve semantics:

| Row | Violet (projected) | Z-A master |
|---|---|---|
| `PfxTonemapMode` | 2 | 3 |
| `PfxToeStrength` / `ToeLength` | 0.085 / 0.5 | 0.05 / 0.99 |
| `PfxShoulderLength` | 0.5 | 0.9 |
| `PfxShoulderAngle` | absent | 0.25 |
| `PfxTonemapGamma` | 0.967 | 1.0 |
| `PfxBloomIntensity` | 0.06 | 0.3 |
| `ContrastMid` / `ContrastVol` / `Gamma` by day | 0.5 / 1.0 / 1.0 | 0 / 1.1 / 1.1 (08:00–15:30) |
| `dir_0.Intensity` by day | 6.5 | 3.8 |
| `CbOffset` | 0.045 at night (19:00–07:00) | none |

Violet's toe and shoulder values only make sense for Violet's mode-2 curve. Feeding them to Z-A's mode 3 lifts the blacks and flattens the contrast, which is the "flat lighting". It also removes Z-A's daytime contrast boost.

**Secondary suspect: BC5's projected sky colours and `SkyFogColor`.** The predicted noon zenith is (62, 145, 196), but the measured sky is (147, 156, 186). This is either the same veil or a sky/fog mismatch. Which one can't be separated statically, so the two specs bisect it.

**Fix candidates, built in memory at prepare time like FT/BC5 (nothing staged in Git):**
- **A, `env_bc_wrld6`.** BC5's Violet sky block on BC3 (Violet neutral ambient, probe and sun hue), **without** BC4's post rows and Violet sun intensity. Z-A keeps its own tone curve, bloom and contrast, so the grade is native to Z-A. The profile is 141,792 bytes, sha `b71786413c03…`. Outside Sky it is verified identical to BC3.
- **B, `env_bc_wrld7`.** BC3 only: Z-A's sky, fog and post. The profile is 51,156 bytes, sha `1331e263…`, which matches W11's BC3.

How to read the two runs:
- If both lose the lavender, the post rows were the cause; adopt A.
- If only A keeps it, BC5's sky mapping is the cause; use B's sky, or rework the BC5 colour mapping.
- In both runs the remaining green should be compared against Violet's Poco Path for hue, not only brightness.

## Specs (`D:/Games/Paldea/temp/id-ready.txt`)

`ID_poco.py` is a new runner. It mirrors `W4P2_poco.py` but swaps in the profile, so `W4P2_poco.py` LABELS was not changed. It sets `W4T2_run.profile` and adds the BC3 and BC5 paths to `OLD`, so that a stale profile read fails verification.

| # | Spec | Fixture | Light |
|---|---|---|---|
| 0 | static: `ID_poco.py --stage` (**already done**: 135,752 new bytes, hard links otherwise, `claude2/w4t2/p1_vga1-w4t2cxn`) | | |
| 1 | `id-poco-a-spec.json` | cxn | `env_bc_wrld6` |
| 2 | `id-poco-b-spec.json` | cxn | `env_bc_wrld7` |

- The plans are w4p2-poco3's exact plan (same input, captures and stop frame 14800); only the label and fixture differ.
- Both specs pass `BF_spec_lint --deep`.
- `ID_poco.py --check` passes for both on mh-08.
- `--self-test` passes, including the idempotence and same-length checks.

**Pass criteria:**
- the rock is opaque and crisp, with no stipple and no green bands;
- the grass is green rather than cyan;
- the sky is blue rather than lavender;
- the shadows are not lifted.

Judge A and B side by side with w4p2-poco3, ft-er-off and an SV Poco Path frame.

## Not addressed here

- The w4p2-gym row is out of scope: it is Cortondo on the DU doors stage.
- The square clod shadow is W4P2 issue 3.

## Lead review 2026-12-01: id-poco-a
Cliffs (cxn: depth fade off) now draw as solid rock with no banding. Grade A (Violet sky + Z-A tone curve): grass natural green, sky grey, no lavender, but the scene is still dim/flat vs SV sunny Poco. Compare after id-poco-b (private/id-poco-a-review.png).
