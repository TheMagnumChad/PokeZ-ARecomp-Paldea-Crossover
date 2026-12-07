# UN Titan field staging

The stock and Compass stages use the retained local Violet reference. Each stages 11 W9 encounter placements and result branches at the original field points, plus five W24 Arven placements gated by the corresponding terminal win. A terminal result writes clear work. The EQ/EX route records herb acquisition, feeding and the ride unlock, then recovery as separate checkpoints.

| Titan | Field stages | Ride flag | Status |
| --- | --- | --- | --- |
| Stony Cliff · Klawf | Phase 1, phase 2, first-win interlude position | `FSYS_RIDE_DASH_ENABLE` | Fresh hidden-play spec |
| Open Sky · Bombirdier | Phases 1–2 | `FSYS_RIDE_SWIM_ENABLE` | Static only |
| Lurking Steel · Orthworm | Phases 1–2 | `FSYS_RIDE_HIJUMP_ENABLE` | Static only |
| Quaking Earth · Iron Treads | Phases 1–2, Violet route | `FSYS_RIDE_GLIDE_ENABLE` | Static only |
| False Dragon · Dondozo and Tatsugiri | Dondozo phases 1–2, then Tatsugiri | `FSYS_RIDE_CLIMB_ENABLE` | Static only |

Each profile's private `un/titans-03-<profile>` seal has 368 mount members, one route index and 61 source members. The source members include the Klawf interlude, five discovery sequences, ordinal picnics and fifth recovery. These sequences still need a Z-A event binding. The W9 second phases carry the existing encounter boost. A native Arven battle partner remains unverified.

Static readback verified all 11 result commands and both world-root links for each profile. The [Klawf spec](UN_un-klawf-a01-spec.json) requires separate evidence that a Paldea field KO reaches the boss-result trigger and that Z-A dispatches the imported Herba sequences. It also checks the order of the feeding, ride and recovery flags if playback succeeds. The lead owns native execution.

`BF_spec_lint.py --deep` passed with one inherited 249-character mount path warning. The private QA mount includes twelve existing UC textures and three Violet textures to close the inherited W12 material references. The lead's list is at `D:/Games/Paldea/temp/un-new-specs.txt`.

Set `W21_UN_TITANS=1` to enable the Violet reference QA stage. W21 adds one optional step for 106 total, with 105 outside UN. Its existing suite remains 35 tests because the existing opt-in test covers the new gate. The isolated stock install, full install `--check` and runtime handoff `--check` passed. The full check also reported that the local BC6 host selection lacks matching smoke and Lumiose regression receipts.

The final stock mount inventory has no logical-path collisions across 368 UN and 527 inherited W9 members against the W4, W12 and W16 manifests. The earlier v02 scratch process was stopped during the large W4 copy. Command approval rejected cleanup of its partial hard-link tree at `D:/Games/Paldea/temp/un-mount-dfcc533n`.

## UW

`SI_sv_event_decode.py` traces each Violet `nushi_*_030` discovery event through cave entry to the ordinal selector in main proto `0.8926`. The five `legend_0020` through `legend_0060` picnics use scripted dialogue and a feeding choice. The follow-up `legend_0070` calls `PLAY_DEMO('d100')`.

`UW_titans.py` seals stock and Compass `un/titans-06-<profile>` over the matching UN v03 stage. `W21_UN_TITANS=1` selects the new stage. The W9 kind-20 terminal result writes clear work and the win flag that makes this Titan's Arven available. The talk rows play the discovery and picnic dialogue, select the ordinal from the other completed Titans, and open the native feeding menu. Declining leaves the menu available on the next talk. Accepting sets the W7 ride flag after the feeding beat. Klawf unlocks dash, Bombirdier swim, Orthworm high jump, Iron Treads glide, and Tatsugiri climb. The fifth completed route calls the locally converted d100 through DemoPlay before recording `EVENT_END`. The feeding checkpoint also allows that recovery to resume on saves with previously enabled riding abilities.

The dialogue adaptation runs at UN's existing Arven placements. `UW_recovery.py` uses the SU conversion for the fifth timeline, retargets the cast to demo-scoped actors and stages its model, material, animation and audio dependencies. The cave wall is static in the recovery demo. Z-A uses its existing player animation because the Violet player clip set has no Z-A equivalent in the stage.

The [fresh Klawf spec](UW_uw-klawf-a01-spec.json) is listed in `D:/Games/Paldea/temp/uw-new-specs.txt`. It requires the two native command-8 victory writes from the W9 bound result rows, then the ordered herb, picnic, dash, feeding and completion writes. Both v06 seals passed readback. The trigger matrix exercised all 120 completion orders on both profiles with fresh and pre-enabled ride flags, plus interrupted recovery. The trace fixtures rejected a missing, reordered or duplicated write. Native field KO dispatch, prompt timing, demo playback and the persistent riding effect still need the lead's hidden replay.

Deep lint passed with the inherited 249-character path warning. Both opt-in W21 dry runs verified the generator and stage manifest. The W21 suite passed 35 tests, runtime-handoff `--check` passed, and full `--check` validated 108 steps. The full check reported that local BC6 host selection still lacks matching smoke and Lumiose regression receipts. The check logs are under `D:/Games/Paldea/temp/uw-*-v06.txt`.
