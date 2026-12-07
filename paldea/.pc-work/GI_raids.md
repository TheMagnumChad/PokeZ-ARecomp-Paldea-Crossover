# GI Poco crystal raids

CV selects the W9 boss encounter, spawner and transform tables. CV_raid_native.py lines 131–146 clone the native Absol boss rows. The trainer-derived overworld spawner places the attendant. CL_raids.py lines 140–189 likewise connect the encounter to a boss spawner and arena. This identifies the battle entry path. The eventual choice of packed or loose model remains unverified. No Poco CV/CL raid run directory was present under private/unified-za-qa on inspection.

The FA 1-star control selects stock Pichu (0172/00). It uses a single-crystal replay stage. The mh-16 module pins its alias inventory and schema digest to the stock Violet FG daily rotation, whose manifest has 62 staged sites. CV_raids.py rejects sidecar replay generation at lines 201–202 and rejects this rotation as a replay at lines 265–276. Changing the FA label or host alone cannot produce the requested control.

A new runner must select a site from the pinned rotation, verify the species and FG alias together, and place the private arrival at that crystal. Mount W4X/st02, FT BC5 and EZ-v6-01. Run the stock control with mh-16 routing enabled in mode 1. Check boss model reads, visible admission and result writes, followed by a fresh Continue. For an SV-only site hold for the mh-17 packed host and W12P assets with GE revision textures. Use a stop at or before frame 15800. Neither run has been demonstrated.
## GI2: specs written (2026-12-01, static only)

**Runner.** `GI2_raid_run.py` (new; CV_raids and the FG stage are unchanged). It mounts the whole FG sidecar stage read-only and pins only the private arrival to one site (`specs a|b --site <FG site id>`). Species, rotation row, FG alias, result row, talk row and attendant position are checked together. `check <plan>` is the static check; `run <plan>` is the slot job.

**Mounts.** W4X st02 p1_wrlv with BC5, W12-02 plus the GE additions (42 files, sealed once at private/GI2/ge-delta-01 by `prepare`), EZ-v6-01, FG. The FG p1_wrld roots are replaced by links from the p1_wrlv roots (raid container plus an empty court container). FG's field_scene_area is left out: W4's registry owns it, and its `ba_battle_area_0359_01` row equals FG's (as in W9X). FG's other 83 changed registry rows are therefore not mounted.

| | (a) `gi2-raid-a01` | (b) `gi2-raid-b01` |
| --- | --- | --- |
| Site (FG rotation row) | RaidPoint_5_1_21 (14), 432 u from the Poco anchor site | RaidPoint_1_1_6 (25), 166 u |
| Boss | 3-star Noibat, Z-A's own model and moves | 5-star Haxorus, W12 model only, stock move params |
| Host | za-mh-16, `LARECOMP_CV_SIDECAR=1` | za-mh-17, cv-sidecar=1 + `LARECOMP_W12P_PACKS=1` |
| Needs | mh-16 build, `mh-smk-play-17`, `mh-smk-cont-17` | mh-17 build and -18 smokes, sealed `w12p-trainer-packs-03` |
| Queue | D:/Games/Paldea/temp/gi-ready.txt | D:/Games/Paldea/temp/held-after-w12p.txt |

No Pichu control: Pichu is in the FA CL replay, not in the FG rotation. Stop is 15500.

**Not covered.** Neither spec wins the battle, so there is no result write, sidecar latch, Save or fresh Continue. That needs a win route and a continue leg. Also unverified: the attendant spawning from a p1_wrld sub-scene under the p1_wrlv root, and (for b) whether the loose `_bousou.trpokecfg` is read beside a W12P pack.

**Noted, not changed.** `CV_raids.mount` links its field_scene_area as a second mod beside the W4 world's registry, so only one of the two can win. Check this before relying on the older CV replays.

`BF_spec_lint.py` gained a `gi_raid_ingredient` manifest branch and lists `gi2_raid_run.py` as a QA runner.

**Static verification.** `check` and `BF_spec_lint.py --deep` pass for both specs (warning only: the W4 world's longest path is 249 characters). A dry mount of (a) with the W4 world stubbed to its two p1_wrlv roots completed in 165 s: W12 117,076 files, GE 42, EZ, FG 974, courts and root patch. The (b) pack mount is untested (the packs are not built). The full W4 copy did not finish within 10 minutes under the dry run, so both specs use the 3600 s timeout.

**Leftovers (safe to remove):** D:/Games/Paldea/temp/gi2-dry-01 (partial W4 copy) and gi2-dry-02.

## GS raid win and fresh Continue (static)

Run gi2-raid-a02 after mh-16 and its GI2 smoke prerequisite. It keeps the private lumiose-open-01 seed for the tested arrival route. W9 used absol-pre-01 for story progression and separate boss QA tuning. GS borrows its held-lock move and catch inputs for six segments without importing that overlay. Reward timing and party strength are unverified. Inspect the capture sequence for the boss defeat and reward screen before accepting the manual X/R/A Save. The runner requires a native latch of this site's alias and checks its two lanes in the generation bound to main.

Then run gi2-raid-a02c from the first leg's private save copy. It checks the matching hash, generation and full bitmap in the fresh load log. Both specs were deep-linted; the first passed, and the second needs the first leg's save and receipt before it can pass. Longest estimated mount paths are 249 and 250 characters. The ordered spec paths are in D:/Games/Paldea/temp/gs-ready.txt.
