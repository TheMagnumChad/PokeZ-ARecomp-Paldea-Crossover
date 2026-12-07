# AX3 Slate & Plum Set

AX’s f03820 side view shows a hard break where the neck meets the shirt opening. The f03920 back view shows the wide SV collar and shoulder silhouette. AX used a Z-A neck and adjusted the SV collar around it. The sleeve volume, torso proportions, and fabric response still came from the fitted SV garment.

AX3 uses Z-A’s **Suspender Pants Set** for the full outfit. The original cloth and `upperbody_skin` rows keep their vertex and index buffers, UVs, weights, and mesh selectors across all three LODs for both player bodies. The material aliases resolve to the original Z-A albedo, normal, layer mask, occlusion, specular mask, and palette. The only look change is swapping the normal mode’s first primary cloth color from index 18 to 8, a dark plum. The contrast stays on stock sky gray at index 22. Native shading and fabric detail use the same inputs as the stock set. **Slate & Plum Set** is an original colorway with the stock trim and silhouette.

## Private stage

`D:/Games/Paldea/pc-agent-20261114/private/w10/academy-uniform-03/receipt.json` seals 24 files totaling 762,040 bytes and records SHA-256 hashes for the source assets and each staged file. The private wardrobe seed selects the owned Belted Romper slot, which temporarily points at the recolored Suspenders model in this replay. The stock Suspenders slot provides the comparison in the same lighting.

## Native check for Claude

Use [AX3_native_spec.json](AX3_native_spec.json), label `paldea-unified-za-w10-ax3-look-01`. It schedules 16 captures and stops at f06700. The harness uses the retained `lumiose-open-01` seed copy and the established hidden, muted input route.

- f03500 confirms the Outfit preview and the Slate & Plum label. f03710 checks the front at Y zoom. f03820 and f03920 sample the side and back with the same input as AX. f04070 and f04230 sample the return and opposite side. Check whether the visible skin joins the body naturally as the collar moves across the silhouette.
- f04660 and f04840 attempt to preview the stock Suspender Pants Set two rows above the candidate, with a second camera angle. Confirm the stock name and model in the captures before comparing tonal range, highlights, and fabric detail. If the private seed’s entitlements prevent a preview, use the retained f03500 stock Belted Romper from `supplied-wardrobe-open-01` as a lighting reference. f05170 checks the return to Slate & Plum.
- f05850, f06210, and f06580 show the return to the field, a walk, and a camera turn. Check the neck under movement, the cuffs, trouser hems, and material response. The replay reports the candidate resource reads and whether it also saw the stock Suspender model. The screenshots decide visual acceptance.

## Wardrobe candidates after visual acceptance

| SV garment family | Z-A base to evaluate |
| --- | --- |
| Spring school separates | Suspender Pants Set for a long-trouser silhouette. Evaluate Cardigan & Blouse Set when a separate collared top matters more. |
| Summer school and athletic outfits | Blouse & Skort Set for short hems, or native tee or polo plus tailored shorts where the wardrobe supports separates. |
| Autumn layers | Cardigan & Blouse Set or the native Overalls & Shirt Set where the silhouette needs bib coverage. |
| Winter uniforms and cold-weather outfits | Native trenchcoat or overcoat with trousers. Match the closure and coverage before choosing a finish. |
| Legwear, shoes, bags, headwear, eyewear, gloves, and phone cases | Use the corresponding native slot and match coverage or attachment. Use native straps and attachment points on wearable items. |

The stage and replay inputs passed static readback. Stock styling, palette, and continuity still need in-game visual acceptance. The additional families are candidates for later work.
