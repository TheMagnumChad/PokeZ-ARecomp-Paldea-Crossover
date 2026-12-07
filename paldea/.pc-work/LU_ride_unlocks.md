# LU · W8 Titan ride unlocks

All five Boolean keys are listed in the private W7 registered-name manifest (lines 405–411). The crossover uses the exact SV names in Z-A's W7 system flag table. No sidecar is needed for these keys. EQ traces the pairing to Violet Lua proto 0.1867. The table describes the planned gates and the evidence available before implementation.

| Ability | SV flag | Our flag (W7) | Gate mechanism | Status |
|---|---|---|---|---|
| Dash | FSYS_RIDE_DASH_ENABLE | FSYS_RIDE_DASH_ENABLE | Host gates dash input and the normal-to-dash GroundKinesis speed/acceleration change. Reuse the W8 dash values and measure the effective multiplier from a matched run. | W8 has dash code. Mounted speed gain and Titan gating are unverified. |
| Swim | FSYS_RIDE_SWIM_ENABLE | FSYS_RIDE_SWIM_ENABLE | Host gates mounted water entry and Floatation. Resolve a water-volume enter/exit signal before using it to apply and restore values. | Floatation offsets are provisional. The canal route hit dialogue. A dialogue-free shore and water transitions remain unresolved. |
| High jump | FSYS_RIDE_HIJUMP_ENABLE | FSYS_RIDE_HIJUMP_ENABLE | Host gates the charged launch tier. Keep the normal jump and compare impulse and peak height for matched tap/hold inputs. | Base jump worked. Charged parameters and gate remain unverified. |
| Glide | FSYS_RIDE_GLIDE_ENABLE | FSYS_RIDE_GLIDE_ENABLE | Host gates the mounted glide transition, sink clamp and glide kinesis/stamina. Trace airborne hold/release and landing. | Z-A's Rotom predicate is separate. Sustained mounted glide and gating are unverified. |
| Climb | FSYS_RIDE_CLIMB_ENABLE | FSYS_RIDE_CLIMB_ENABLE | Host gates mounted wall entry and ascent. Trace wall loss and ledge exit, then clear climb state and restore the correct vertical motion on exit. | Wall ascent worked. Exit behavior and Titan gating are unverified. |

## Titan stages and flag writers

| Titan | Terminal win enables cave stage | Cave scenario | Event that sets the W7 ride flag |
|---|---|---|---|
| Klawf | VS_NUSHI_IWA_2ND_FINISH_WIN | nushi_iwa_030 (w08) | The IWA picnic finishes feeding the ride partner and sets Dash. |
| Bombirdier | VS_NUSHI_HIKOU_2ND_FINISH_WIN | nushi_hikou_030 (w09) | The HIKOU picnic finishes feeding the ride partner and sets Swim. |
| Orthworm | VS_NUSHI_HAGANE_2ND_FINISH_WIN | nushi_hagane_030 (w14) | The HAGANE picnic finishes feeding the ride partner and sets High jump. |
| Great Tusk / Iron Treads | VS_NUSHI_JIMEN_2ND_FINISH_WIN | nushi_jimen_030 (w10) | The JIMEN picnic finishes feeding the ride partner and sets Glide. |
| Dondozo and Tatsugiri | VS_NUSHI_DRAGON_3RD_FINISH_WIN (Tatsugiri) | nushi_dragon_030 (w18) | The DRAGON picnic finishes feeding the ride partner and sets Climb. |

EX proposes entering through the next W24 Arven talk at the matching cave after clear and before EVENT_END. Its replacement for EU's bundled victory writes records clear at terminal victory, FOOD_GET at herb acquisition, the ride bit at successful feeding, and EVENT_END at recovery completion. Use the W7 game-thread setter with readback. Serialize the handler, resume from the persisted milestones, and accept existing EU completions. The recovery ordinal counts prior EVENT_END flags. The current Titan key selects the ability independently of that ordinal. The converted picnic callback and live save/resume are pending.

## Proposed ja-ride addition on mh-25

Z-A's movement data supplies tuning values. The inspected FieldPlayer/W8 paths expose no bindings from these five W7 keys to mounted transitions. The W8 ride Boolean tracks mounting, and the native Rotom glide and full-dash predicates address Z-A's own flags. Use host gates for all five, keeping native on-foot predicates intact.

In a successor of ja-ride, reuse W7's registered-flag scan for a per-save five-bit snapshot. Require W7 readiness and the active field, refresh after feeding and save/continue transitions, and clear on field loss or save changes. Treat missing or unreadable keys as locked. Keep this reader separate from the EQ/EX writer. Deliver the snapshot to the mounted W8 input/state paths before they change kinesis or commit transitions. The ja locomotion feed runs after its original call and serves rider animation, so filtering at that feed alone would miss movement decisions. Extend the W8 interface in the successor using its existing movement owner and restoration paths. Avoid adding another writer for the same kinesis fields.

Later hidden validation should cover all flags off, each flag alone, out-of-order feeding, continuation after each milestone, existing EU saves, and dismount/field transitions while an ability is active. Measure the per-ability gaps in the table using private saves. Static sources are IV_riding.md, EQ_titans.md, EX_herba_scenes.md, W7_arrival_flags.md, MH25_merge.md and za_ride_mount.c. No native execution was performed.
