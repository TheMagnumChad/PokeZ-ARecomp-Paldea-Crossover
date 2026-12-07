# MB storage retention (D: usage)

Goal: keep the project's D: footprint small without breaking anything code reads. All tools live in `.pc-work/MB_*.py`, are **dry-run by default** and **refuse `--execute` while a native test is active** (`D:/Games/Paldea/temp/native-test-active.json`, written by `lead_slot_runner.py`; a stale file whose PID is dead counts as idle).
Python: `C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe -B`.

## Hard rules (every tool enforces them)
1. Never delete anything listed in or referenced by `D:/Games/Paldea/temp/qa-protected.txt` (SECTION 1/2/3).
2. A QA run label is also protected when any `.pc-work/*.py|json|md` or `D:/temp/held*/queue*` file names it (MB_common.references). Reason: the earlier cleanup removed `data/` of runs the MH prepare chain reads.
3. Runs always keep `receipt.json`, `game.log`, `romfs-reads.log`, root files, `data/logs`, `data/build/frames`, `data/za/build/frames`, `data/za/logs`.
4. Runs newer than `--days` (default 2) are never touched.
5. No scan while a native test runs except one folder at a time at idle priority (`Start-Process` + `PriorityClass=Idle`). Never `du` the whole drive.

## Tools
| tool | purpose | default |
|---|---|---|
| `MB_common.py` | shared: protected labels, reference scan, native-active check, safe `rm_tree` (never follows links) | – |
| `MB_du.py <root> --depth N --out f` | physical-size report (hardlinks counted once) | read-only |
| `MB_sizes.py <list> <out>` | physical size of an explicit candidate list (`#run` suffix = only what the run pruner would delete) | read-only |
| `MB_prune_runs.py [--days 2] [--labels a,b] [--keep x] [--sizes] [--execute]` | strip `data/` (mods, build...), `save/`, `data-home/` from old unprotected QA runs, keep logs/receipts/frames | dry run |
| `MB_stage_revs.py [--family f] [--sizes] [--execute]` | families of stage revisions (`moves-03c..07`, `za-mh-NN`, `tm-01..04`, `chars3*`...): highest = current, lower with **zero references** = PRUNABLE; referenced ones are kept | list only |
| `MB_dedupe.py [--roots a,b] [--min-mb 64] [--out f] [--execute]` | exact duplicate large files -> NTFS hardlinks (full hash verified on `--execute`) | dry run |

Lead procedure: read `D:/Games/Paldea/temp/mb-dryrun.txt`, then (no native test running) run `MB_prune_runs.py --execute`, `MB_stage_revs.py --execute`, `MB_dedupe.py --execute`, in that order; re-run the dry runs afterwards (should show ~0).

## Caveats
- `MB_stage_revs` groups by name only. Review by hand: `chars3` vs `chars3h` (one family), different tails (`za-mh-17` vs `za-mh-17-s`) are separate. "refs" counts a token equal to the folder name in sources; a path built at runtime (prefix + number) is invisible, so a PRUNABLE rev that a script builds dynamically would be missed: check `refs=0` ones of live families before running `--execute` (the dry run lists them).
- `MB_dedupe` hardlinks: editing one copy in place changes all. Project norm is new files/stages, never in-place edits of sealed stages.
- Logical vs physical: `MB_prune_runs --sizes` reports logical bytes (hardlinked runs overcount); `MB_sizes` reports physical.
- Earlier cleanup this task (done, step1): 154 unprotected A runs + 3 cache/shader trees via `ky-delete-A.py`/`li-delete` (D free 659.9 -> 675.2 GB).
