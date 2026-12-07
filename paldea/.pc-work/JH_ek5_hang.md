# JH: ie-ek5-a stuck on the "Bonus Cards" loading screen

Static analysis only. No game, compiler or commit. **The cause is not proven.** The retry below is a test, not a confirmed fix.

## What happened
- The stall is **not** at the Nemona battle. All 18 captures, from f4220 to f15750, show the loading tip. The first load, the boot jump into the house area `p1_ekhm` (A at f3010), never ends.
- So Mom, the doors, the starter menu, the battle and the tf21 pre-battle call were never reached. This run says nothing about them. The runner still reported `passed`.
- The game stayed at 60 fps. Its periodic report gives area `p1_ekhm`, with x = 10.625 (the landing's x; y and z are cut off in the log).
- Last loose reads, in order: `p1_ekhm` root and sub-scenes, 8 terrain `.trcol`, `a_t01_i01` models, animations and textures, then `light/env/fel_t01_i01` (`.trlgt` and 2 probes). A few packed `arc/data.trpfs` reads follow within about 0.1 s, then the trace has nothing more.
- No read failure is logged. The host does not log failed lookups (FO_refcheck.md), so absence was checked statically.
- Queue log `lead-t3-q4.log` has only this EK5 run. There is no earlier EK5 run to compare with.

## Ruled out
| Check | Result |
|---|---|
| `FO_refcheck.py --qa ie-ek5-a` | 35 misses, all `ik_pokemon` `.trmtr` -> `.bntx` from the W12 port; none in the house or the party |
| Wider scan of the ek5 stage's `.tr*` / `.bntx` strings (data tables, messages, scripts skipped) | 0 unresolved |
| Staged but unread | only other-language messages and the non-`_0` scene aliases |
| House animation companions in the SV source | none missing from the stage (the cause of the earlier town stall) |
| MAX_PATH | longest mounted path 233; none >= 260 |
| Target area | `p1_ekhm` has a registry row and scenes, and was loaded. It is the ek5 mod's own area; `p1_wrlv` (HB) is not involved. The exterior is stock `t1` |
| Registry row | same shape as `p1_acad` (a new room area that loads), apart from the light selectors |

## Suspects, ranked (unproven)
No earlier run found in `unified-za-qa` loaded a `DU_interiors.room_files` room (no other run read a `fel_*_i*` light). Controls with new areas that do load (`cl-ehd-w*`, `p1_acad`) use different content.
1. **SV room animation controllers** (`24hour`, `time_trannsition`, TV graphs): a component that never reports ready. All their files were read.
2. **SV room light `fel_t01_i01`** used unconverted: the last content loaded; earlier outdoor lighting work projected SV values into a Z-A profile.
3. **House collision blocks** (8 re-encoded `.trcol`) or the **house NPC sub-scene** (Mom spawners).

The order of 1 and 2 is a judgement call.

## Retry: `paldea-jh-ek5-a`
- Spec `D:/Games/Paldea/temp/jh/jh-ek5-a-spec.json`, listed in `D:/Games/Paldea/temp/jh-ready.txt`. `--dry-check` and `BF_spec_lint --deep` pass.
- [JH_ek5_run.py](JH_ek5_run.py) mounts the EK5 layer, then edits only the mounted copies. The sealed `private/ek5` stage is unchanged.
  - `anim`: drops the TV and time-transition objects and every `AnimationComponent` in the house scene.
  - `light`: gives `p1_ekhm` the stock `p1_acad` light selectors.
- Same input and captures as ie-ek5-a. The lint does not see the two mounted-copy edits; they add no new file references beyond stock light names.
- **Bedroom renders at f4220/f8900:** one of the two edits was it. Bisect with `JH_EK5=anim`, then `light`, each under a fresh label. The house will look different (no TV, stock lighting).
- **Still the tip:** neither is the cause. Next, drop the house NPC sub-scene, then swap the room collision for a flat floor.

`EK5_ek5-b` and the DU-based rooms (EA, EB, EH, DY, DW) use the same importer. Hold their native tests until this is settled.
