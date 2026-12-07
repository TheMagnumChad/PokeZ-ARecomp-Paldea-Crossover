# W10C · Uva Spring Uniform on Z-A's own garment (academy-uniform-05)

Claude W10 child, 2026-11-29/30. Static work only: no game run, compile or lock. Everything is private on D:.

## What it is

The **Uva Spring Uniform** is Z-A's stock **Suspender Pants Set** (`drs0004`). Its stock **Blazer & Shirt** necktie row (`upb0005`) is added, and the colours and crest come from the player's own Violet Uva Spring Uniform.

- The neck, `upperbody_skin`, the shirt, trouser and suspender geometry, the cloth skeleton (collar bones), normals, AO, specular and rim masks are stock Z-A. Jaw-to-collar continuity, proportions and shading are therefore the stock garment's own.
- The Violet garment was only used as a design source. It is the AE rig-fit stage `academy-uniform-01` (receipt `75cad0e4…`), which was built from the local Violet romfs.

| Design element (Violet Uva Spring) | How it is carried on the Z-A garment |
| --- | --- |
| Light-grey shirt | Shirt layer B → new palette cell 31 (239 grey; Violet 190 over the Z-A albedo) |
| White collar | Collar UV islands → layer G → cell 32 (white) |
| Uva indigo trousers | Trouser layer R → cell 29 (84,72,139; Violet 69,59,116 over the Z-A albedo) |
| Uva indigo cuffs | The whole native Z-A cuff panels (the UV islands at the wrist) → layer R. The purple stops on the stock seam |
| Uva tie | Stock Z-A necktie mesh. Its material is the stock Blazer `tops` material, with palette cell 30 (69,56,135) on its base layer |
| Black suspenders, brass hardware | Strap albedo recoloured to Violet black, keeping the Z-A leather detail (texture gutter included). The brass is stock |
| Grape-shield crest, left chest | Redrawn at 0.1 mm/px from the Violet crest patch, then supersampled into a 2048² albedo (~55 texels across, 3.4×3.8 cm) |
| Hip pocket facings (Z-A only) | Moved to the trouser layer as deep indigo so they don't read brown |

Palette cells 29–32 are unused (placeholder green) in stock `p0_pallete11_90`. A private copy (`*_uva_pal.bntx`) fills them. Shade rows use the stock shade ratio of cell 8 (indigo/tie), 15 (shirt) and 1 (collar). The BC7 readback error is ≤1/255.

All three material modes and every colour choice in the `.trmmt` resolve to the Uva cells, so the replay looks the same whichever colour the seed has selected.

## Private stage

`D:/Games/Paldea/pc-agent-20261114/private/w10/academy-uniform-05/` holds 32 files, 14,865,484 bytes. The receipt SHA-256 is `5c39b7ea39bfaf461bdf312e04ca0d20132a4eb2a5dc1ebbade8ce7d56a66000`. It records:

- the hashes of every stock input;
- the Violet source receipt;
- the build report: cells, texel counts, crest frame, tie push-out per LOD and patched colour tables.

Restaging is deterministic. A second `--stage` reproduced the same receipt.

Both bodies are covered: p1 and p2, 3 LODs each. The replay slot is the owned **Belted Romper Set** (`dressup_item_group_208`), renamed "Uva Spring Uniform", as in AE/AX/AX3. Files go under `p?_drs0008_00_short/`:

- model, `.trskl`, `.trmmt`;
- the three `.trmtr` files;
- 3 × `.trmsh`/`.trmbf`;
- `_uva_alb` (2048), `_uva_lym` (1024), `_uva_pal`.

None of the added paths shadows a stock member. This is checked against the archive and the loose index.

**AX3 failure cause (for the lead).** `w10-ax3-look-01` read the candidate's `trmmt/trmdl/trmsh/trmtr/trmbf` at boot and then stayed on the loading screen. Its model still names `p?_drs0004_00.trskl`, but that skeleton was never copied into the Belted Romper folder. This stage ships the skeleton as `p?_drs0008_00.trskl` and repoints the model's `ModelSkeleton` table.

`AE_player_fit.native_model(..., has_aux=True)` writes a string into that table slot, so don't use it for skeletons.

## Check spec

[W10C_native_spec.json](W10C_native_spec.json) has the label `paldea-unified-za-w10c-uva-01`, with control [W10C_native_control.json](W10C_native_control.json). It takes 17 captures and stops at f06700.

- The seed is `lumiose-open-01`, run hidden and muted with private save copies. The input prefix is the working `w10-ax-neck-02` route; `--check` enforces that prefix. The rest is AX4's stock-comparison and field tail.
- `W10C_uva_spring.py --check` passes. `--replay` is for the lead's slot only. It mounts the sealed stage, then reports whether all six core files and the three Uva textures were read for either body.

| Frames | Look for |
| --- | --- |
| f03500 | "Uva Spring Uniform" label and full outfit in the preview |
| f03710, f03750 | Front at Y zoom: open collar, tie knot, crest sharpness, strap hardware |
| f03820, f03920 | Side and back: neck → collar continuity (stock), straps crossing, tie hanging clear of the shirt |
| f04070, f04230 | Return and opposite side |
| f04660, f04840 | Two rows up: the stock Suspender Pants Set (if owned) for a side-by-side of shading and highlights; check the name |
| f05170 | Back on Uva Spring |
| f05850, f06210, f06580 | Field, walk, camera turn: cuffs, tie motion (rigid to spine, as stock), crest at distance (mips) |

## My quality assessment against stock Z-A (Blender previews)

The private previews are in `D:/…/w10/W10C/render-final/`. Each one shows the stock Suspenders, the candidate and the Violet reference, plus crest and cuff close-ups.

- **Native:** the silhouette, neck opening, collar fold, pintucks, sleeve gathers, cuffs, strap hardware and fabric shading are untouched stock Z-A. Nothing from the Violet mesh is on the model. The side view is exactly as smooth as the stock outfit, because it *is* the stock outfit.
- **Design fidelity:** colours, white collar, indigo cuffs, black straps with brass, tie and left-chest crest all match Violet.
- **Deliberate differences, because the base is native:**
  - The trousers are Z-A wide-leg instead of Violet's slim cuffed leg.
  - The collar is open, so the tie sits as a loosened tie in the V. Violet's collar is buttoned.
  - The back strap junction is Z-A brass, not Violet's navy octagon.
- **Risks the replay must settle:**
  - Tie clearance: the push-out was up to 10 mm at LOD0 and 13 mm at LOD2 against the shirt front. The tie is rigid (no cloth bones), as on the stock blazer.
  - The 2048 albedo, where stock Suspenders use 1024.
  - The shirt may read slightly whiter in-game than Violet's light grey. If so, lower cell 31.
  - The previewer's IkCharacter compositing is an approximation: mask A is the base layer and R/G/B sit over it. The stock blazer tie (A-only, BaseColorIndex4) supports this reading.

## How this generalises to the whole SV wardrobe

1. **Pick the Z-A base by garment structure, not by mesh fit.** The census `W10C_census.py` → `private/w10/W10C/za_wardrobe_census.json` lists Z-A's 25 tops, 15 bottoms, 15 all-in-ones and the accessory slots.
   - Match the coverage and closure first: long or short sleeve, collar, layers, hem length.
   - Z-A garments are split into named mesh rows (e.g. Blazer = jacket / shirt / necktie / pin / skin). Accessories such as ties, pins, frills and brooches can be transplanted as rows or mesh parts between garments of the same body. They use base-rig joints only, so they need no new bones.
2. **Project the Violet look onto the Z-A UV in 3D** (`W10C_project.py`). The AE rig fit already puts any Violet garment on the Z-A rest pose. For every Z-A texel, take the nearest Violet surface point and sample its albedo. This gives the Violet design in Z-A UV space: regions, colours, emblems, trims.
3. **Colours go through the Z-A palette.** Classify the projected design into the Z-A layer-mask channels, snapping to whole native UV islands (collars, cuffs, panels) so colour changes land on stock seams. Then:
   - write the Violet colours, divided by the Z-A albedo under them, into the unused palette cells of a private palette copy;
   - point every `.trmmt` colour choice at them.
4. **Print details go in the albedo.** Straps, leather and other unlayered parts are recoloured with their luminance detail kept. Emblems are redrawn from the Violet patch geometry at high resolution and supersampled into the albedo (upsample to 2048 when an emblem needs it). Normal, AO and specular maps stay stock.
5. **Deliver** under a replay slot or new SKUs, with the model's `.trskl` (if any), all three material modes and all LODs. Seal it with a receipt and a hidden replay spec.

The same pipeline covers the remaining Academy and wardrobe sets:

| Set | Z-A base |
| --- | --- |
| Summer Uniform | Blouse & Skort Set (`drs0006`), or a short-sleeve top with Chino Shorts |
| Autumn Uniform | Sweater Vest & Blouse (`upb0008`): closed collar, knit vest over full sleeves, plus the stock tie row |
| Winter Uniform | Blazer & Shirt (`upb0005`), which already has a stock tie and pin: crest on the pin or chest, plus Uva trousers |
| Naranja editions | The same build with the Naranja (`ver_00`) albedo as source (`sv_mode` `normal`) |
| Other SV tops, bottoms, shoes, bags, hats | The nearest Z-A item of the same slot and closure |

Only a garment with no Z-A structural match (e.g. a Violet-only silhouette) would need an SV mesh. Even then, use the Z-A neck/skin rows and the AX collar transfer only as a fallback.

## Files

| File | Role |
| --- | --- |
| `W10C_uva_spring.py` | Stage, `--check`, `--replay` |
| `W10C_build.py` | Blender: projection, palette, mask/albedo, crest, tie merge, materials |
| `W10C_project.py` | 3D Violet→Z-A UV projection |
| `W10C_tex.py` | BNTX ↔ RGBA (sRGB kept), BC encode via texconv |
| `W10C_preview.py` | Blender previews |
| `W10C_extract.py` | Stock closure extraction |
| `W10C_census.py` | Z-A wardrobe census |
| `W10C_native_spec.json`, `W10C_native_control.json` | Hidden replay |
