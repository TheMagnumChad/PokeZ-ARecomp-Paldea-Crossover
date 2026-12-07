# DN · Terarium centrepiece and DLC lighting

Claimed for static implementation. No W4D3 partial files were present in .pc-work. Claude holds the native window.

## Donor identification

The selected SV area's management scene names the reflected su1 and su2 area tables. All 11 Kitakami main rows select `fel_su1_master`; all four Terarium main rows and Central Plaza select `fel_su2_master`. Both resolve under `env/fel/<selector>/<selector>.trlgt`. Subarea overrides include caves and the entrance passage. They are geographically local and do not select four different outdoor biome lights.

The DLC2 resident scene contains one centrepiece template at (1000, 975, -1000), with model, collision and animation components plus script, VFX, sound and state children. W4Z's static unwrap retains the first three.

## Static projection

The in-memory build from the retained local Violet 4.0.0 fixture produced 35 render resources, including all three named mesh/buffer LOD pairs, the skeleton, loop and material clips. All 1,436 source collision triangles converted to 29 Z-A blocks. No refused or skipped faces. The numbered and logical resident scene aliases bring the total to 66 files. None overlaps the stock Z-A catalogue. The frame uses its own colour texture on the dome's Unlit shader as a fallback for BGJewel. The two crystal rows retain their colours. The three Water rows use the native canal integer settings. These are static readbacks; the script-controlled animation, particles, sound, frame Fresnel and event state are outside the static unwrap.

Each projected light has 23 source-identical scalar/colour rows, including the BC3 ambient and sun rows, same-name sky/light-shaft rows and distance/horizon fog. Kitakami produced 49,080 bytes (SHA-256 `d6664715ab8081358a0022a13cd5b35171d52d776dc6c0bb649a8491a8625b92`), Terarium 50,892 (`b6340f3a12967bb481bb709335a32bbd64303bf9fcd116958e0f1bfc5510cc69`). The renderer still uses its native sky mesh and gradient. SV's multi-band gradation and scattering have different native inputs. Remapping a white gradation band directly to Z-A's horizon caused the earlier BC2 washout.

SV also has local light appliers. The su0202 XL environment scene assigns `env/fel/fel_su2_domeobj_0/fel_su2_domeobj_0.trlgt` to one LightApplierComponent. That file contains one `Spot_domeobj_0` group. The su0201–04 streaming scenes reference different irradiance-volume files with spatially indexed groups. They have no BC3 outdoor colour rows. Neither those baked volumes nor the local spotlight are in the area-wide projection. The two master Sky groups name moon, stars, cloud colour/flow and weather-mask textures.

## Polar sheen

Readback of all 16 SV terrain materials found `EnableLayerFresnel=True` only on 20_02, 21_02, 20_03 and 21_03. The stock Z-A ground donor's `GroundVertexBlend3MT` permutation has `RoughnessIntensity` and `RoughnessIntensity1` and the packed maps' green roughness channel. Neither the permutation nor its parameters include layer Fresnel. Roughness can narrow highlights across a layer, but cannot supply SV's angle-dependent mask. DN retains W4's layer roughness and records the missing sheen for the Polar captures.

## Release and pans

DN composes on the two W4D2 parity worlds in a separate source-scoped `private/chatgpt/DN/dlc-01` release. The area IDs stay `p1_dk1v` and `p1_db2v`. The root, registry, manifest and DN payloads are fresh files; the remaining world assets are verified hard links. Incomplete work resumes against the same manifest digest. A completed release accepts identical inputs on retry. The Terarium collider window includes the 29 always-loaded blocks.

The standalone layers have been written and re-read under `D:/Games/Paldea/pc-agent-20261114/private/chatgpt/DN/dlc-01/layers` for the local Violet QA fixture. Kitakami has one file and Terarium has 67. Configured installations read their selected SV image and use a source-specific workspace. Scarlet has not been exercised.

| Lead order | Spec | Readiness |
|---|---|---|
| Prerequisites | [Kitakami W4D2 stack](unified-za-w4d2-k1-stack-st01-spec.json) and [Terarium W4D2 stack](unified-za-w4d2-b2-stack-st01-spec.json) | Both composed W4D2 manifests are absent in the local fixture. |
| 1 | [DN staging](unified-za-dn-dlc-st01-spec.json) | BF spec lint passes. Heavy, resumable, 3,600 seconds. |
| 2 | [Plaza pan](unified-za-dn-plaza-a01-spec.json) | Start (1136.61, 177.269, -909.77), clear on W4D2's SRT-v2 index. The dome is high to the northwest. |
| 3 | [Polar pan](unified-za-dn-polar-a01-spec.json) | Start (379.63, 396.51, -1031.11), W4D2 Polar start. The dome is high to the east. |

The pans use a private Lumiose save copy, hard-linked assets and internal right-stick sweeps at both pitch limits. Each requests 17 captures and stops at frame 15,800. Both BF lints report one pending input, the real DN-composed Terarium manifest. Re-lint after staging. The runner requires complete reads of the area root, regional profile, dome resident scene, model, material and at least one mesh LOD. Inspect the frames for visibility, transitions and shading. A read alone cannot establish those outcomes.

A controlled composition fixture for each area used the real regional profiles, dome assets, Z-A registry and private travel mount. Both passed an interrupted hard-link write, resume, identical second seal, base-file preservation, and hash readback through the replay mount. The binder also passed from an empty selector and from both mainland BC selectors. These checks did not use the full W4D2 worlds. No heavy composition, compiler or native game run was started.
