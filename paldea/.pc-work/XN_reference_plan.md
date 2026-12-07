# XN reference plan: reading Violet screenshots for skin, iris and hair (Nemona first)

Requested from the user: 3 Switch screenshots, Pokémon Violet, normal daylight, default camera, no photo filters:
(1) Nemona's face filling the screen (talk close-up, Cabo Poco or the school gate); (2) her whole body ~2-3 m away
standing in sunlight on an open route; (3) the same distance partly in shade (tree or building shadow).
Our side of the comparison: the same moments in a VH run (f12400-12490 close-up, f13600 battle distance), same light.

## Numbers read off each screenshot (all as CIE LCh, D65, from the PNG's sRGB pixels)
| # | Number | Region | Condition | Use |
|---|---|---|---|---|
| 1 | Skin lit L, C, h | forehead + upper cheek, lit side; 3 patches of 8x8 px, median of their medians | shot 1 and 2; skip pixels with specular highlight (L > 95) and freckles (local min) | target for the skin layer mean: compare with our run's same patches; decide tone rule a/b/c or none |
| 2 | Skin lit/shadow ratio L_lit/L_shadow and hue shift h_shadow - h_lit | same cheek or neck/arm across the terminator | shot 3 (both sides visible) | ShadowingColorLayer ratio (now stock 0.692,0.528,0.415): keep or refit |
| 3 | Iris L, C, h | outer iris ring (exclude pupil, gold crescent and glint): annulus between 55 % and 85 % of iris radius, median | shot 1 | iris layer-1 colour / emission fold: our run's same annulus must match h within 5 deg, C within 10 % |
| (+) | Hair lit and shadow L, C, h | black hair crown (lit) and nape/under-strand (shade); green streak lit | shots 1 and 3 | HAIR_SHADOW (now neutral 0.45) and hair BaseColor |

## Procedure
1. Save the screenshots under D:/Games/Paldea/temp/xn/sv-ref/ (private).
2. Same patches on our frame: pick them by landmark (eye corners, nose tip), not pixel coordinates; the camera differs.
3. Compare in LCh, never RGB ratios (round 16: R/G mixed hue and chroma). Exposure differs between the games, so
   compare h and C exactly, L only as ratios (lit/shadow, skin/hair, skin/shirt white).
4. Normalise exposure by the shirt: L of her white shirt in light in each image; scale our L by L_sv_shirt/L_ours_shirt.
5. Decide per item: within tolerance (h 5 deg, C 10 %, L ratio 5 %) = no change; else refit the one constant it
   drives (XN_SKIN_ALPHA/XN_SKIN_MODE for skin, iris L1/emission fold, HAIR_SHADOW) and rebuild one Nemona subset.
6. Apply to all characters only after the Nemona subset is judged in game (skin rule stays OFF until then).
