# Academy uniforms in the W10I wardrobe

All eight uniforms appear in the saved wardrobe runs. None has enough coverage for a 1:1 sign-off. Frame numbers below identify frame_NNNNN.png under D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa/w10d-{uva,naranja}-06/data/build/frames. The poses are stationary. The comparison uses the recorded SV garment and palette references in W10D_uniforms.md (especially lines 99 and 125). Exact colour under matched lighting and fidelity to the original SV mesh remain unverified.

| Uniform | Verdict from the saved views | Uncovered |
|---|---|---|
| Uva Spring | Partial. 03500 shows purple trousers and purple-toned shoes. At 03710 the dark suspenders run uninterrupted to the belt and partly cover the chest crest as accepted. At 03820 the near cuff meets the glove without an obvious gap. | Clear three-quarter and rear, rear strap routing, sock detail under trouser hems. |
| Naranja Spring | Partial. 03500 shows orange trousers but the same purple-toned footwear as Uva. Check the equipped shoes against the SV target before accepting the whole outfit. The striped tie, light-blue blouse and dark suspenders stay distinct at 03710 and 03820. | Clear three-quarter and rear, rear strap routing, sock detail. |
| Uva Summer | Torso looks consistent. 04680 and 04760 show the purple tie centred between the collar points. At 04840 the fitted sleeve meets the bare upper arm without a visible cut. 04940 shows the hip bag and most of the back, 05040 the sleeve crest. | Square rear and full-length views for socks and shoes. |
| Naranja Summer | Torso looks consistent. The orange tie sits below the pale collar at 04680 and 04760. The sleeve band and exposed arm read continuously at 04840. Gold sleeve crest visible at 05040, hip bag visible at 04940. | Square rear and full-length views for socks and shoes. |
| Uva Autumn | Torso looks consistent. At 05580, 05680 and 05780 the purple tie ends inside the vest V. Gold horizontal puffer channels remain legible around the side at 05880. No visible tie fragment below the V or arm breakthrough. | Rear panel, rear accessories, socks and shoes. |
| Naranja Autumn | Torso looks consistent. At 05580–05780 the orange tie stays inside the dark V trim. Blue quilt channels and dark hem remain continuous toward the side at 05880. The quilt matches the recorded SV construction. | Rear panel, rear accessories, socks and shoes. |
| Uva Winter | Partial. At 06460 the dark lapels frame the purple tie and the crest peeks out at the accepted position. At 06640 the near sleeve clears the glove. No obvious stretched patch on the visible jacket. | Clear three-quarter and rear, far wrist, socks and shoes. |
| Naranja Winter | Partial. Grey lapels, orange tie and a partly exposed gold crest are visible at 06460. The near cuff and straight side pocket read cleanly at 06640. | Clear three-quarter and rear, far wrist, socks and shoes. |

Across the inspected views there is no obvious open neck or wrist seam or major texture stretch. The headphones, gloves, hair and collars obscure portions of those boundaries. The black Summer hip pouch is the save's accessory per the earlier equipment check. The exposed back at 04940 shows no diagonal shoulder strap. A missing bag strap cannot be diagnosed without matching the equipped SV bag. Spring suspenders are visible independently. No season-specific lower-leg assessment is possible from the zoomed shots.

## Capture plan

GB_uva_spec.json and GB_naranja_spec.json use the existing verified W10I stages with fresh private run labels. Each requests full-length front, three-quarter and square rear views in that order. Spring uses 03500/03660/03850, Summer 04500/04660/04850, Autumn 05500/05660/05850 and Winter 06500/06660/06850. Check the selected row and actual yaw on each returned frame. Both specs passed BF_spec_lint.py. Neither replay has run.
