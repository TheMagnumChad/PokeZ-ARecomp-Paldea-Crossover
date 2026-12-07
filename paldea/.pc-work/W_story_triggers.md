# Task W · Violet story trigger joins

The private `chatgpt/W/story_triggers_01.json` lists each of the 12 `event_pos_event_base` instances, six `field_popup` instances and 56 script or collision-trigger templates with original scene, name, template path and component set. The twelve bases are six `high`/`low` pairs in `town_c02_field_streaming_s`. The six popups belong to `c01_both_01_field_streaming_l`. The script subset contains 42 collision triggers. The census reports `[0,0,0]` and `00_00` for all 345 templates. These are unverified parent-transform fallbacks, so each selected entry keeps the source pair and leaves world position and tile empty.

The reader decoded 110 exact `.trsog` members, two revisions each for 54 `common_*` groups and `champ_0030`. The champion-named archive carries the matching numbered groups. The type census found 54 nonempty root-vector-4 groups and 1,422 nodes with direct typed strings. Empty vectors say only which vector is empty. Each member carries its own size and SHA-256. The report contains no dialogue text.

| Task N stage | Original source join | Remaining event binding |
| --- | --- | --- |
| Bedroom and Mom | The retained bedroom actor is `a_t01_i01_mama`, template `tr0880_mother`. `common_0040` separately places `npc_event_common_0040_mama`, that same template, and the Mother script. `common_0010` and `common_0030` have exact indexed members. | The bedroom callback and kitchen message row are open. |
| First Clavell conversation | `common_0040` places `npc_event_common_0040_headteacher` with `tr0080_principal`. The closed home front-door control read the exact matching candidate English pack. | Exact consumer and reward operand. |
| Estate and starter choice | `common_0060` and `common_0090` place the three typed elemental starter actors and the principal. The retained estate/Quaxly run is the route witness. | Which actor request presents each choice and grants the selected starter. |
| Nemona | `common_0088` places `npc_event_common_0088_rival` with `tr0040_rival`; exact `common_0065` members also exist. | The beach battle request and original invitation row. |
| Poco Lighthouse, Inlet Grotto, Los Platos, Mesagoza and Academy | Task N and O retain route and landing observations; the private branch census includes the typed original opening object IDs. | Branch-specific trigger owner, parent placement and original story operand. |
| Treasure Hunt | `common_0300` contains six rooted objects in each revision, including a rival and bike; W7 confirms the literal `FSYS_UI_SCHOOLMAP_COMMON_0300`. | The original ceremony completion and the saved free-roam flag or work value. |

All 15 event IDs from the 24 opening-map objective rows have both original groups. Twenty-two objective destination-title suffixes join 11 exact W7 `FSYS_YMAP_SCENARIO_*` literals. Two use the generic `ymap_title_01_00`. None of the 110 group payloads contains an exact NUL-terminated W7 inventory literal. Treat the objective joins as map data, with scenario read/write behavior still open.
