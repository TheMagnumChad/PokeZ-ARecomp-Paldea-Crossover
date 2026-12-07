# AX wardrobe neck seam

The retained Uva Spring replay shows a hard color and silhouette break beneath the Z-A player's jaw at f03200 and f03500. A crop at f04990 shows the dark neck against the jaw and collar in the field. The same-save stock f03500 preview shows the native skin tone continuing from face to neck. The retained readback identifies the replacement p2 mesh, buffer, map and material and the Uva bottoms albedo. AE verified delivery and wearability. The seam fails visual acceptance.

## Geometry and material evidence

The read-only audit matched the indexed triangle streams and material spans byte for byte between the source and the staged uniforms in all 24 body/season/LOD combinations. AE retargeted vertex positions and joint IDs while preserving those spans. Both Spring control variants use the same buffers as their corresponding additive Spring entries.

Spring's `tops00_skin` is an independent index span inside the tops row. It has 170 triangles and 127 vertices in each primary mesh and shares zero vertex indices with the cloth span. Its weights include `head`, `neck`, `spine_03` and both hand-roll joints. The p2 skin span reaches Y=1.42219 in the fitted rest pose. It references the SV tops albedo, normal and mask through AE's relocated texture paths. The native map targets it with `color_skin`. The retained and stock skin material rows and adjacent fabric materials share the `Opaque` render mode.

The stock Trench Coat, Belted Romper and Overalls & Shirt references carry `drs_upperbodyskin_mesh_shape` in every LOD for both body variants. The map selects it alongside the cloth row and binds `upperbody_skin` to `color_skin`. Its material references the stock `sh_upperbody` and `sh_body_skin` textures. The p2 Romper's primary skin row has 194 triangles and 117 vertices, with neck and head weights, and reaches Y=1.40059. At the retained static fit's neck apex, the SV-derived surface sits 0.02160 model units higher than the three stock references in the rest pose. Screen-space clearance remains a visual check.

The stock maps also carry `type_lwb` and `apply_lwb`, with different field-8 values across the short, intermediate and long references. Their native mask effects remain unverified here. The p1 Overalls & Shirt default mode applies `color_skin` to the `body` fabric material as well as `upperbody_skin`. Bone weights alone would also catch collar fabric. For original garments, isolate skin at the indexed material span using the material and texture evidence together, then use weights to identify coverage. Keep the dedicated native skin composition and fit the fabric edge against it per body variant and LOD. Check the collar, wrists and exposed lower-body coverage in motion.

## Stock close-up check

The only new runnable spec is [AX_stock_neck_spec.json](AX_stock_neck_spec.json). Claude can queue it through the ordinary native slot to get a reference for original garment fitting. It uses the same authenticated `lumiose-open-01` seed and wardrobe route as the existing stock control. No plain-avatar seed with a verified wardrobe route was found in the supplied seed set.

- f03500 captures the Belted Romper before zoom. At f03710, confirm Y zoomed the preview and the jaw, neck and collar are visible.
- f03810 and f03900 sample rightward rotation. f04080 returns toward front, and f04220 samples the left. Pick the sharpest front and side views and adjust right-stick duration if the view misses the profile.
- Check that the stock neck and jaw meet, then check collar overlap at the sides and back. The camera timing and close-up quality are pending a native run.

## Wardrobe coverage

AB lists 1,694 SV source rows. Tops and bottoms appear as material and mesh partitions of complete outfits, so a split design would require new slots and explicit pairing rules. The selectable categories are socks/legwear (180), shoes (213), bags (177), hats/headwear (578), eyewear (250), gloves (174), full outfits (44, including the eight base seasonal rows), and phone cases (78). AB records original shop references and style-card predicates. Z-A shop assignments and live palette selectors remain open. Original garment batches can use the audited skin and fit checks before shop integration.

## Evidence hashes

| Evidence | SHA-256 |
| --- | --- |
| AX private audit JSON | `dcb168041e2840e261cc0c07c099a4f8fa5ac3d4f3c51fe591f21d538c4d0f14` |
| AE layer receipt | `75cad0e496711dd708796af419f2c7bdc4f4fd750e0452f68f624f5bd397f2a4` |
| AB catalogue | `e9a3289fbafac5cb26867a25e52741d765d6fcc97d13a6b006df54998757a91c` |
| Retained AE f03200 | `b57543ae13070a842d276aaba5eba4d6cc21cd91bc2a7a6e0ab27906f46591f5` |
| Retained AE f03500 | `748c7f10f01edf48446f7f1012e5fb77b8ae408790ce62abafb0a6b35dbebe0c` |
| Retained AE f04990 | `8d7d2b10b4d66b0cfabb1dacb8f425a07d34f8c92fbdc5d71bbbf67253da355a` |
| Stock f03500 | `7bfad2f738be60281c681ca73911c7c4123563395931f070f263d56602010b26` |
| Stock p2 Romper mesh | `1dcc9fc6a6d29641c8c52c5eab619fbb084115f858cd432fe91d4fd2bf1661f5` |
| Stock p2 Romper buffer | `017957ea0f8121a3136717fe10edd073f867deaea3552a18fcfd90c14e598957` |
| Stock p2 Romper material map | `35f0727a8280cc54a03ae004900bbc82315d4018e75fdb3fd3e713334f9be508` |
| Stock p2 Romper material | `93aa7feeed9ba3a25be4672a15b31a1d3c204b56d7089d8a9bfdee489b713624` |

Run the static audit with `D:/Games/Paldea/Tera/Tera-Setup/python/python.exe -B .pc-work/AX_neck_audit.py`. It reads the original archives and sealed AE inputs and prints metadata only. The saved output is `D:/Games/Paldea/pc-agent-20261114/private/w10/AX_neck_audit.json`.
