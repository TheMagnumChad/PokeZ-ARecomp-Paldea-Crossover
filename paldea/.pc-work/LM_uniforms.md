# W10 uniform capture coverage

Both W10I stages passed the static receipt check at 140 files each. The retained `-06` traces show all four p2 outfit palettes per edition, and the GB frame review confirms all eight outfits appeared. Live coverage is partial because the saved views leave rear framing, footwear and parts of the seams unreviewed. Body identifiers below follow the wardrobe assets (p1 male, p2 female).

| Colourway | Season | Female (p2) live capture | Male (p1) staged only |
| --- | --- | --- | --- |
| Uva | Spring | `paldea-unified-za-w10d-uva-06` | `academy-uniform-16`, `paldea-unified-za-lm-p1-uva-01` pending |
| Uva | Summer | `paldea-unified-za-w10d-uva-06` | `academy-uniform-16`, `paldea-unified-za-lm-p1-uva-01` pending |
| Uva | Autumn | `paldea-unified-za-w10d-uva-06` | `academy-uniform-16`, `paldea-unified-za-lm-p1-uva-01` pending |
| Uva | Winter | `paldea-unified-za-w10d-uva-06` | `academy-uniform-16`, `paldea-unified-za-lm-p1-uva-01` pending |
| Naranja | Spring | `paldea-unified-za-w10d-naranja-06` | `academy-uniform-17`, `paldea-unified-za-lm-p1-naranja-01` pending |
| Naranja | Summer | `paldea-unified-za-w10d-naranja-06` | `academy-uniform-17`, `paldea-unified-za-lm-p1-naranja-01` pending |
| Naranja | Autumn | `paldea-unified-za-w10d-naranja-06` | `academy-uniform-17`, `paldea-unified-za-lm-p1-naranja-01` pending |
| Naranja | Winter | `paldea-unified-za-w10d-naranja-06` | `academy-uniform-17`, `paldea-unified-za-lm-p1-naranja-01` pending |

The user accepted the Winter crest under the lapel, the Summer sleeve crest and the fixed ties in the two -06 captures. The Autumn pattern decision is open. SV uses a quilted puffer vest without argyle, and W10I shows quilting in the retained views.

- `GB_uva_spec.json` and `GB_naranja_spec.json` are already in `lead-q2.txt`. Both pass BF lint, both outer labels and inner QA directories are fresh, and `GB_orbit.py` mounts the checked W10I 16/17 stages. Each batches four p2 outfits with front, three-quarter and rear views.
- `LM_p1_uva_spec.json` and `LM_p1_naranja_spec.json` batch the same views for p1, using the current W10I stages. BF lint reports one blocker per spec, the missing `lm-lumiose-p1-01` supplied seed. The retained wardrobe seed uses p2. Supply an authenticated private p1 copy with the same Lumiose start and owned wardrobe rows 208/207/205/210 and its receipt under `private/unified-za-qa/_supplied-saves/lm-lumiose-p1-01/`, then re-lint. Confirm the four p1 reads, actual selected rows and camera yaw in the resulting trace and frames.

## LT seed provenance

The female wardrobe control uses `lumiose-open-01`. The supplied-save stager extracts the original main from the user's archive and records its size and SHA-256. AV also pins the receipt and main hash in its regression cases. The LM runner requires supplied-save provenance, and the shared QA runner verifies the main against its receipt before copying it. The separate QA continuation route requires a successful QA run receipt. A gender-edited private copy does not qualify for either LM's supplied input or a QA continuation receipt on its own.

Both LM specs now record the user-supplied male Lumiose prerequisite. BF lint was run again and reports one blocker for each spec, the missing `lm-lumiose-p1-01` seed. The user needs to provide the male Lumiose save with the four wardrobe rows listed above.
