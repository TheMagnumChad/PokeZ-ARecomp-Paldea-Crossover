# DT town NPCs

## Cortondo handoff

The active release is `D:/Games/Paldea/pc-agent-20261114/private/chatgpt/DT/dt-cortondo-a02`. Its `placements.json` lists each human's SV descriptor, appearance, world position, yaw in radians, movement, W24 key/template ID and separate talk/bubble references. The 60 source holders yield 34 standing humans, 26 appearances and 12 converted W24 templates. All six conversions pending in a01 were available in a02. Its `pending.json` is empty. The layer occupies 5.06 MiB and references its W24 assets by hash.

Run `DT_cortondo_fixture.py dt-cortondo-a02` with the Codex Python and `-B` for static readback. The lead's single native walk is `unified-za-dt-cortondo-plaza-a01-spec.json`. Spec lint passes. The W4Town p1_wrlv overlay is still required before the walk can launch. Gameplay appearance, movement and interaction await that run.

## Earlier investigation and work log


Claimed the static assignment. Claude holds the native slot. The layer and walk specification depend on town geometry and converted SV character templates.

The W4Town count includes Pokémon, collision objects, and vehicles with nested human riders. DT reads the actual scene hierarchy to find each human's descriptor, appearance, and world pose. DR's two world NPC scenes contain 100 and 133 human appearances. W24 v2 maps SV appearance entries to 4000-series template IDs. Its manifest must match the current converter revision. SV stores interaction text and overhead bubbles separately, including conditional cases in the DLC property sheets.

The source join resolves 644 Paldea humans, including eight nested riders, and all 233 DLC humans. All 877 appearances match a W24 cast key. A two-actor source-bound fixture round-tripped the new scenes, nine transform registrations per actor, placement and asset tables, template table, message pairs and dialogue rows. The three source scenes contain stationary human motions and no human walk route. SV story-conditioned lines are retained in the banks with their predicate IDs in the placement ledger. Only unconditional lines are bound until the corresponding Z-A story state exists.

Cortondo restart: checked DT's static slot and found an existing implementation. Auditing its inputs and outputs against the reduced brief.
Audit: W4Town identifies 60 t03 holders. The prior writer selects all regions. Narrowing source selection and keeping the existing W6C transform, placement and dialogue builders.
Scoped the extractor to t03. Readback found 34 standing humans across the 60 source holders, 9 spoken references and 29 bubbles. W24 currently resolves 28 placements; six are pending. The layer pins W24 assets by hash.
Built sealed private release dt-cortondo-a01: 34 layer files, 28 placements, 6 TODOs and 2,848 W24 dependency hashes. The W4Town p1_wrlv overlay manifest is absent; its walk remains gated.
W24 completed the missing conversions during the audit. Published a fresh dt-cortondo-a02 release with 34 mapped humans and zero TODOs; a01 stays sealed. The walk wrapper checks the town stage, release hashes and named W24 witnesses before invoking QA.
Authored one plaza walk from the street beside No014. It attempts the spoken interaction, walks across the plaza, and names the separate popup witness. Spec uses 18 captures, stop frame 15800, timeout 2400 seconds.
Spec lint passed. The first fixture run reached source pose comparison and exposed a tuple/list difference in the test reader; normalized the source coordinate representation before comparing.
Fixture passed the real source join, rotated-carrier pose, missing-model TODO, binary placement/asset/template join, stock GluePlugin, 306 registrations in nine groups, 29 dialogue rows and 9 independent spoken triggers. The remaining 20 dialogue rows contain only bubbles.
Final static verification passed for the complete a02 fixture, including exact line bytes across all 11 destination languages. The fresh walk spec linted OK; the prerequisite check stopped at the absent W4Town manifest before QA.

## DT3 town layers

[DT3_settlements.py](DT3_settlements.py) accepts `stage TOWN` and `fixture TOWN` with the Codex Python and `-B`. The slug follows `dt-` in the release names below. Use `combined` for the union, which also includes Cortondo a02. Building with an existing release name refuses the write. The counts fixture reads the scene leaves, placement and transform tables, spoken triggers, talk rows, and all eleven message banks.

Paldea uses W4Town's exterior holder lists. Kitakami uses DR's Mossui, Hall and Loyalty Plaza actor families, including Mossui's Pokémon Center nurse, plus the separate Timeless Woods fieldwork camp. The Terarium uses Central Plaza and the four plaza-local biome groups. Battle trainers and outlying biome field groups are outside this settlement census. DLC records join the DR scene and child path back to SV, checking the descriptor, appearance and world position before staging. Conditional dialogue remains in the source ledger. The staged trigger and bubble counts cover unconditional lines.

The combined layer rebuilds the shared tables and message banks across the three areas. Each area has its own streamed settlement scenes. A single-area mount uses the W4Town Paldea world or the composed DR regional world. The [Levincia walk](unified-za-dt-levincia-south-a01-spec.json) targets two southern street residents. Spec lint passed with 18 captures, stop frame 15,800 and a 2,400-second timeout. Static prerequisite checking reached the missing W4Town overlay. Native walking and interaction await that stage and the lead's test window.

Each private release is under the DT staging root. Counts are placed / TODO. Each row was added after its count fixture passed. The private pending.json identifies each unresolved appearance and its reason.

- `dt-cabo-poco-a01` | 2 / 0
- `dt-los-platos-a01` | 22 / 0
- `dt-artazon-a01` | 79 / 0
- `dt-porto-marinada-a01` | 66 / 0
- `dt-medali-a01` | 60 / 0
- `dt-zapapico-a01` | 37 / 0
- `dt-montenevera-a01` | 20 / 0
- `dt-alfornada-a01` | 37 / 0
- `dt-cascarrafa-a01` | 133 / 0
- `dt-levincia-a01` | 150 / 0
- `dt-mesagoza-exterior-a01` | 4 / 0
- `dt-mossui-a01` | 47 / 0
- `dt-kitakami-hall-a01` | 50 / 0
- `dt-loyalty-plaza-a01` | 4 / 0
- `dt-woods-camp-a01` | 1 / 0
- `dt-central-plaza-a01` | 44 / 0
- `dt-canyon-plaza-a01` | 7 / 0
- `dt-coastal-plaza-a01` | 12 / 0
- `dt-polar-plaza-a01` | 9 / 0
- `dt-savanna-plaza-a01` | 7 / 0
- `dt-combined-a01` | 825 / 0
