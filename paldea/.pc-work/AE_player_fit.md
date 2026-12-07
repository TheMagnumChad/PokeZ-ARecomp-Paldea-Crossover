# W10 Academy uniforms on the Z-A player

`AE_player_fit.py` fits Spring, Summer, Autumn and Winter for the two player outfit variants, with original Naranja and Uva materials. The static run processed 34,798 indexed vertices across 24 LODs. The private stage lives at `D:/Games/Paldea/pc-agent-20261114/private/w10/academy-uniform-01`. Its `receipt.json` records SHA-256 and byte length for each file in both layers.

## Geometry and materials

Task L identified the two uniform packs. Task AB found eight player SKUs and assigned each body to one representative model. The seasonal selector actually picks one of four sibling `drs00`–`drs03` models inside each pack. The fitter resolves each sibling by logical path and uses the original English item bank to identify its season.

The fitting follows the receptionist method released in receipt `ab894f4299ff99613fab745e1b0e3f69ffd71ca53c1527602ed5fe8647c8be2b`. It matches active weighted joints by name and shared parent chain, checks both inverse binds, and blends the rest-space transforms. It transforms positions and tangents, uses the inverse transpose for normals, and preserves the original indices, UVs, tangent handedness and quantized weights. It updates the vertex joint IDs, mesh palettes and bounds and reads each emitted mesh and buffer back. Summer has three extra cloth joints at IDs 114–116. The fitter keeps their offset and hierarchy and recomputes their inverse binds against the Z-A hips and upper legs. Native simulation of those cloth joints needs its own evidence.

Each outfit uses a Z-A All-in-One material map. Spring and Winter use the long-trouser composition from the stock Trench Coat set, Summer uses the short composition from the Belted Romper set, and Autumn uses the intermediate Overalls & Shirt composition. The choices follow the fitted hem heights. Each map uses the native skin control and original uniform material tables. Dedicated texture paths carry the original BNTX mip chains. The Spring bottoms albedos confirm the edition assignment using the decoded source mip. The approximate mean RGB is (207, 90, 58) for Naranja and (69, 58, 114) for Uva.

## Wardrobe and acquisition

Mount `academy-additive/romfs` on a private Z-A 2.0.2 test profile to try the independent rows. It adds eight distinct All-in-One entries to `dress_up_data.bin`, eight groups to `dress_up_group_data.bin`, English names, and eight zero-price test purchases to `dressup_02_select7_lineup` at shop `dressup_2_02`. The entries use the store's existing `force_condition`. Acquisition through this test shop and ownership through Z-A's save path still require a native run. Violet's base-uniform rows are free and appear in none of its 74 purchase assortments. Their original award event is unresolved. The temporary test shop gives the lead a path to check acquisition while that award is being traced.

| Season | Violet p1 and p2 IDs | Z-A Naranja SKU | Z-A Uva SKU |
| --- | --- | --- | --- |
| Spring | 7004, 7000 | 3160101 | 3170101 |
| Summer | 7005, 7001 | 3180101 | 3190101 |
| Autumn | 7006, 7002 | 3200101 | 3210101 |
| Winter | 7007, 7003 | 3220101 | 3230101 |

The slot IDs, translated model selectors, stock table input hashes and every generated file hash are in the private receipt. The additive layer uses distinct model paths. Its new model lookup, shop visibility, save ownership capacity, translations beyond English, accessory compatibility, and Summer cloth motion need native checks before integration.

## Native replay for Claude

Queue `AE_native_spec.json` under the ordinary shared slot as `paldea-unified-za-w10-ae-spring-fit-01`. It mounts only `spring-control/romfs` in a fresh QA directory and uses a private copy of the retained full-access `lumiose-open-01` seed. This replay temporarily substitutes the stock Belted Romper slot with Uva Spring for both player variants. The stock save, label and input baseline come from `supplied-wardrobe-open-01`. The wrapper runs the hidden and muted Z-A harness with scripted input.

1. At frame 3500, confirm the All-in-One preview says **Uva Spring Uniform** and shows the uniform's purple bottoms and original shirt detail.
2. At frames 4620, 4990 and 5400, confirm the player returns to the field and wears the uniform when walking and turning. Compare neck, wrists, knees and shoes against the retained stock control. Look for gaps, doubled skin and clipping.
3. Review the wrapper's trace readback for the selected player model, material map, primary mesh/buffer, material table and Uva bottoms albedo. The trace verifies delivery. The captures decide rendering and pose acceptance.

The replay exercises the fitted model through a known owned slot in wardrobe and field. The independent shop entries and Save/Continue are a later native check. Static generation and a second readback use `D:/Games/Paldea/Tera/Tera-Setup/python/python.exe -B .pc-work/AE_player_fit.py --stage`. The same interpreter can verify the prepared replay with `-B .pc-work/AE_player_fit_qa.py --check`.
