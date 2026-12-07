# DX town Pokémon and ridden props

Claimed the static DX work. DT accounts for 825 human placements. Compass identifies town_t07 streaming members as candidates. Point-to-town membership and native spawn admission require independent evidence.
Decoded the Lumiose main_Kaenjishi placement to its npc_pokemon_668_m data row, standing AI, and t1_place_npc_object holder. The SV field resident scene has named subarea town colliders with an invalid_encount_area property. The validated Compass layer changes pokemoncenter.SymbolPokemon from true to false and supplies none of the four t07 streaming aliases.
The three world_npc sources yielded 252 companion holders, 17 vehicle/prop holders and 79 player-only blockers. Eight mounted humans resolve to DT IDs. The selected models close over 55 SV asset files. W12 -02 and W16 v6 admit 251 companions. Los Platos has one additional Tauros form 1 awaiting the W12 -03b seal.
Staged dx-towns-a01 against the combined 825-human DT tables. The source-mesh join found 180 Compass points across five towns, including one in Artazon and zero in Zapapico. A separate diagnostic W5 zone contains the projected species pools. The ambient layer can mount independently.
Staged dx-towns-f3-a01 against the W12 -03b plan as a second private release. Its 252nd companion is Los Platos Tauros form 1. Mounting this release requires DI to match the final W12 catalog and personal table to the plan. The -03b model receipt is currently absent.

## Private releases

Both releases live under `D:/Games/Paldea/pc-agent-20261114/private/chatgpt/DX`. Each contains the holder ledger, hashes of the three source scenes, per-town scene pairs, combined DT and DX tables, vehicle assets, and the optional W5 zone. The input was the local Violet 4.0.0 fixture. Scarlet remains unverified.

| Release | Companions staged | Static props | W5 encounter rows | Manifest SHA-256 |
| --- | ---: | ---: | ---: | --- |
| `dx-towns-a01` | 251 | 17 | 73 | `3eb6046631db6ff0734da87a1708a480da1f1c3b5bc2f9a051fbd36788ad2f10` |
| `dx-towns-f3-a01` | 252 | 17 | 78 | `12266c2b3b13f97a3d8caffb4056b3090323ab1e29e723720bc9d77d6c1ba427` |

The Z-A standalone companion donor uses a placement NPC with an empty human asset ID, an encounter-data ID in the **field Pokémon data table**, standing AI action 0 and home range 0. DX retains that route and joins the species, form and sex from each SV model component. A stock unconditional placement supplies the appearance condition. DT supplies the native holder and retains all 825 human placement rows. Separate scene and transform entries carry each companion's SV world pose. W16 v6 supplies the behavior catalog and identifies each admitted model's temperament and locomotion. Whether Z-A's companion actor consults the wild reaction record is a live question.

The vehicle census contains eight standalone ride props, eight ride props with a human and one bird-and-taxi assembly. The three distinct SV models resolve through their descriptors or direct model component. The scanned 1,442 Z-A NPC object templates contain no matching rideb, ob0101, ob0059 or taxi path. DX adds static model components at the original holder poses. Each of the eight riders resolves to the human already present in DT. Seated animation, bone attachment, motion, per-appearance material switching and taxi service remain unverified or unimplemented. The two WildBool02 and four Sleep motions and the four explicit Pokémon size overrides are retained in the ledger and use standing placement. The 79 no-trespassing objects have source coordinates and template IDs in that ledger. Enforcing their player-only collision semantics still needs a Z-A filter.

## Wild Pokémon in towns

The point query uses the triangles from each of SV's 12 named resident town colliders, transformed into field coordinates. The pool join uses the Compass Paldea point and roster bytes from W13, the selected edition, biome weights, levels, medium, time and scenario conditions. The W5 table writer encodes the result in the private `p1_wrlv_wild_dx01` zone, with its own spawner names and root link.

| Town | Stock points inside | Compass points inside |
| --- | ---: | ---: |
| Cabo Poco | 0 | 39 |
| Artazon | 1 | 1 |
| Alfornada | 174 | 126 |
| Cascarrafa | 1 | 5 |
| Levincia | 1 | 9 |
| Other seven towns, including Zapapico | 0 | 0 |

Both DX releases encode 180 point transforms and 30 W5 spawner rows. Artazon's Compass point is ordinal 34531. The base model profile withholds 255 candidate point/roster combinations requiring additional forms. Both profiles withhold 252 candidate combinations with unresolved named-location restrictions. Stock has 177 points inside the same town meshes. These are source point counts. Some town meshes carry an explicit invalid-encounter property, and the validated Compass layer supplies no replacement for that resident scene or the four t07 scene aliases. Its decoded exclusion change allows symbol Pokémon in the Pokémon Center group. The exact scope of SV's other exclusions, native W5 admission, model visibility, encounters and capture are open.

## Reproduction and lead walk

Use `DX_town_pokemon.py --check <release>` and `DX_town_fixture.py <release>` with the Codex Python 3.12 interpreter and `-B`. Build a fresh private name with `--stage <new-label>`, optionally adding `--models 03b` for the W12 form plan. `--ambient-only` builds without requesting a Compass stage. The optional QA ingredient setting `compass_candidates` mounts the W5 candidate zone. It defaults to false.

Fixtures independently decode the staged tables and scenes, resolve all rider IDs, compare the source point projection to both releases, and exercise ambient-only and combined W5 mounts on synthetic W4 roots with real DT tables. Both numbered aliases retain DT and DX after composition. Their original hard-linked payload remains byte-identical.

The lead's spec is `unified-za-dx-artazon-companions-a01-spec.json`. It uses a private save copy, scripted input, 18 captures, stop frame 15,800 and a 2,400-second timeout. Arrival is beside the Skiddo and its nearby human. Direct the visual review at their co-presence, field control, non-battle interaction and the two nearby ride props. The spec passed BF lint. Static preflight reached the missing W4Town `p1_wrlv/overlay/overlay-manifest.json`. No gameplay observation has been made.

Final fixture logs are under the private DX directory in `dx-verification-a02`. The base, form-plan and BF lint checks all exited 0.
