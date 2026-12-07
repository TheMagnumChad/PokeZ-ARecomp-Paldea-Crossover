# MHQ: reorder plan for the lead native test queue

Static review only. No game, build or lock; nothing committed; `lead-q2.txt` not edited.
Proposal: `D:/Games/Paldea/temp/lead-q2.proposed.txt`.

## mh-17 can be built directly

- `MH_build.py build --build-label mh-17` composes from sources in memory (`modules_for` -> `mh17_modules` on top of the mh-16 module list) and relinks. It reads no mh-09..mh-16 build output; none of `private/za-mh-09`..`-16` exists.
- The smokes need only the mh-17 job passed and released (`MH_smoke.host_pin`); cont-18 needs play-18's save. `MH17_run.py` (a22t, fk-ct-fo1) needs the `za-mh-17` receipt.
- `MH_build.py manifest` composes cleanly today for mh-09..mh-17. `BF_spec_lint` passes for the mh-17 specs.
- Risk: mh-17 would be the first merged host built since mh-08. If its stock smoke fails, build intermediate labels to bisect.

## Order

| Block | Jobs | Content |
|---|---:|---|
| A | 6 | a22d, mh-17 build, play-18, cont-18, a22t, fk-ct-fo1 |
| B | 12 | w4p2 poco, pocol, st, ter, gym-st, gym; fk-all-st; ft-er-off/on, ft-ter; w24h ctl, long |
| C | 79 | other game tests, original relative order (EK5, GB, gk, W9X first) |
| D | 39 | mh-09..mh-16 builds, smokes and their module tests |
| E | 7 | Area Zero: az stage, EA rooms, then consumers |
| F | 8 | FS restages, then fy / GD / GF views |
| G | 32 | older DLC stages and views, original order |
| dropped | 6 | commented out at the bottom |

- `a22b` ran and `a22c` was taken off the live queue during this review, so neither is listed. `a22d` is **added** (not in the live queue). I take it to be the follow-up to `GM_area_species.md` (that doc itself made no spec). Its stage `w6c-21d` was still being written during this review; it lints OK now.
- `fk-all-st` must stay **after** the W4P2 jobs: `W4P_polish.md` says to restore `p1_wrlv` with it after `w4p2-st`. If any W4P2 job stops the queue, still run `fk-all-st`.
- FT lighting runs after that restore, so it sees the restored world.
- W9X klawf and the other `p1_wrlv` tests in C now run after the recompose. In the live order some (W9X, EK5, GB, gk) ran before it. Lint does not show whether any of them pins the old stage.

## Dropped (6)

- `fp-ter`: `fp-ter.json` equals `ft-ter.json` apart from labels, and `FT_BC` defaults to on.
- `fb-ter`: bisect control; run only if `ft-ter` shows a defect.
- `w4p2-col-st`: optional stage that leaves `p1_wrlv` changed, with no rerun queued.
- `W24g` mmtp, mmtm, nost: bisect superseded by the W24h converter fix; run only if `w24h-ctl` fails.

## Checks

- No queued label has a `private/runs/<label>` folder, so nothing is stale for having run.
- 35 active specs fail lint today, all on a missing stage or seed. Each sits after the queued job that appears to make it (mapped from specs and docs, not simulated). None are in A or B; in C they are only the w17 `full-c-02` and `flags-e-02` seed chains.
- GH replacements are already in the queue; no queued entry has an FI replacement. 68 have an `FJ_` short-label twin. The originals do not fail lint on path length (warnings stay under 259), so I did not swap them. Swap only if the pre-launch mount check refuses one.

## Option for the lead

Block D has 24 host jobs (8 builds, 16 smokes) and 15 tests. Retargeting those tests to mh-17 would remove the 24 jobs, but it needs new runners/specs. Not done here.

## Applying

The queue is live and the lead has been inserting entries. Before copying, remove entries already run and add any new ones. `claude_lead_queue.py` strips `#` lines on its first pop, so the dropped list survives only in the proposal file.
