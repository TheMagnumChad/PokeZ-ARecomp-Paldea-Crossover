# Task L — Violet wardrobe and Z-A player fitting

The private `chatgpt/L/wardrobe_owners_03.json` catalogue indexes 172 named Violet asset families, 211 model, part and animation paths and 324 shared texture paths. All 535 paths map to their unique expected archive owners in the original directory. The two retained base-uniform descriptors and their exact mesh and material references are listed separately. Variants, colors and unlocks may share a family, so the directory count cannot serve as the selectable-item count.

| Wardrobe category | Candidate families | What the directory establishes |
| --- | ---: | --- |
| Uniforms and full outfits | 16 | Both body prefixes for the base uniform, new seasonal uniform, Blueberry seasonal and League outfits, festival wear and other full sets. The base descriptor binds three mesh LODs per body. |
| Bags | 16 | Base school and other backpack families, plus later school and Blueberry named variants. |
| Hats and other headwear | 47 | Headwear model and named texture families. Hair compatibility still needs part-tag verification. |
| Eyewear | 18 | Eyewear families, including both base-game and later numbered families. |
| Gloves | 16 | Several shared and school variants. Match geometry to the hand and sleeve partition. |
| Socks and legwear | 14 | Legwear families. Some visibility depends on the equipped lower-body part. |
| Shoes | 18 | School and other footwear families. Keep sock, lower-leg visibility and stride checks together. |
| Phone and case-shaped models | 26 | One base phone and 25 numbered prop families. Exact case item and texture mappings are open. |
| Other accessory or dummy | 1 | A named dummy family. Its presence does not imply a selectable item. |

The index also identifies 28 UI, English item-name and shop-related owners and 11 named wardrobe or auction flag candidates. Join these to the exact original acquisition rows before assigning shop, story, DLC or auction ownership to any item. Record source item ID, supported body and color, acquisition kind, shop or event ID, required story or DLC state, and original currency/cost. Stock, save-linked and DLC handouts need their own admitted evidence. Keep unknown ownership unavailable until resolved.

## Fit the first uniform through Z-A’s player wardrobe

1. Start with the exact Violet base uniform and the approved native player body. Resolve its three mesh/buffer pairs, materials, shared texture channels and underlying suit partitions. Pin the source and target rigs and admission receipts. Repeat for the other body variant before enabling it.
2. Reuse the validated fitting math in `za_academy_receptionist_outfit_fit.py` and the player-specific `story_avatar_uniform_*` checks. Join compatible joints by name and hierarchy, verify each inverse bind, and use the weighted source-to-target rest transforms on positions, normals and tangents. Keep weights normalized, reject unmapped active joints, update bounds, and carry the result through all LODs. Validate pose and clipping with hands, collar, knees and shoes in motion.
3. Use a distinct player wardrobe entry. Map full outfits through Z-A’s native All-in-One slot where appropriate. Map separate upper and lower partitions and accessories through the supported player slots. Retain the native body, exposed-skin masks, hairstyles, defaults and unowned entries. A phone case is a phone prop/material selection with its own attachment and animation checks.
4. Resolve the registered color/material selector down to the active texture and mip chain. The retained stock lower-body alias experiment rendered a wrong shared appearance and logged no read of the new texture alias. A pointer edit or a full archive read proves neither the material binding nor correct skin coverage.
5. Add unlock and equip state through the existing customization and Save path after IDs and availability conditions are known. Have Claude verify the preview, actual equip, walk/run, cutscene, cross-region travel and fresh Continue with the same equipped items. Check an unmodified stock outfit on the same build.

The approved receptionist receipt `ab894f42…be2b` proves eight fitted head files, the original face map and nine outfit resources with three LOD pairs and a shared color option. It uses one private NPC part override on the stock Driver carrier. A player outfit also has to compose with arbitrary equipped slots, two body variants and persistence. Existing player tests already give one base model and eight part entries shared by opening and reload. They also exposed a skin-coverage gap in a fitted shorts control. Use the player evidence to choose where to register the asset and the receptionist evidence to validate the fitting technique.
