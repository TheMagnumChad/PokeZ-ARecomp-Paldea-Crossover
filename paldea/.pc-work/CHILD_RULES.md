# GitHub contributors

For a task claimed through GitHub, follow the [root instructions](../../AGENTS.md) and keep progress in the task PR. The following procedures apply only to children working on the original shared Windows installation and its pinned native builds.

﻿# Child task rules (lead, 2026-12-01)

## Context (say this first)
This is the user's private, local mod of games they legally own. All game content is pulled from the user's own copies at install time and stays private on D:; nothing is packaged or redistributed. Tasks are debugging/porting work on that private mod.

Every delegated child (Claude or Codex) follows these. Briefs may just say "Follow .pc-work/CHILD_RULES.md".

## Ponytail mode (user, 2026-12-02; inline copy because skills are banned below)
- Smallest complete change. In order, take the first that works: skip it if not needed; reuse an existing helper/pattern in .pc-work; stdlib; an installed dependency; one clear line; else minimum code.
- No abstraction, wrapper, option, config or "for later" code nobody asked for. Deletion beats addition. Keep the existing structure and conventions.
- Lazy about the solution, never about completeness: update every caller, spec, fixture and manifest your change touches. Bug fix: grep all callers, fix the root cause once.
- Comment only the why. A shortcut with a known limit gets `# shortcut: <limit>, <when to upgrade>`.
- New non-trivial logic leaves one small assert-based self-check (or a --check/--dry-check path).
- Never cut: validation, error handling that prevents data loss, privacy rules, anything the brief asked for.
- Final report ends with one line: what you skipped or did not check, and the risk.

## Context safety (Codex 400 "Bad Request" crashes)
- Do NOT load any skills.
- Never read whole: CHATGPT-TASKS.md, CHATGPT-REPORT.md, CHATGPT-LEAD-HANDOFF.md, CLAUDE-CHECKPOINT.md, W6C_trainer_battles.md, MH_build.py, main.c or any file > 60 KB. Use `rg -n` and read slices (`Select-Object -Skip N -First 40`).
- Every command's output â‰¤ 20 lines (pipe through `Select-Object -First/-Last`, `head`, `tail`); write long results to a file under D:/Games/Paldea/temp and read slices.
- Never print binary, JSON blobs > 2 KB, full diffs, or file lists > 40 entries.

## Crash-resume
- Keep a progress log: append one line per finished step to D:/Games/Paldea/temp/progress-<TASK>.txt (step, file touched, result).
- At start, if that file exists, read it and continue from the last finished step (the lead resends "continue" after a crash).
- Prefer small, idempotent steps; write new files/stages rather than in-place rewrites, so a half-finished step is harmless.

## Codex 400 "Bad Request" (diagnosed 2026-12-02)
- Usage: `python .pc-work/QR_codex_health.py [-n MINUTES] [--json]` (read-only; default window 60 minutes).
- Not caused by task content: ~/.codex/logs_2.sqlite showed 1,213 of 1,220 /responses calls OK in an hour; all 7 failures fell in one 30-second window (12:30:55-12:31:24 UTC), each the same 121-byte plain-text 400 from the OpenAI edge proxy, hitting every live Codex helper at once. Codex treats 400 as non-retryable, so a short edge blip kills every in-flight turn.
- Lead protocol: wait ~60 s, then resume the SAME Codex thread ("continue" + where it was). Never resume instantly (lands in the same blip), never switch the task to Claude, never respawn unless the resume fails twice.
- Children: keep progress logs current so a resume loses nothing.

## Safety
- Host labels: never edit MH_build.py, MH_chain_selftest.py, MH_*manifest*.json or MH_*prove* unless your brief names you the MH editor. Write your module's source + builder + an MHnn_merge.md block; the lead/MH editor merges. Ask the lead for a label number (MH_label_order.md) instead of picking one.
- Never run a compiler, MH_build `build`, a game launch, or take the shared lock. Static work only; the lead runs native jobs.
- Never edit sealed stages, existing host labels' sources, or the user's saves. New stage/label names only.
- Never edit any file listed as a source in an MH_mh-*-manifest.json (e.g. HT_meal_table.py, KP_tera.c, W22 sources); built labels authenticate those hashes. To reuse such code, import it and wrap/patch in your own new file (2026-12-02: TU edited HT_meal_table.py and broke mh-21+ source hashes; lead restored it).
- Don't commit. Paths in specs < 260 chars; fresh slot labels (check private/runs/<label> doesn't exist).
- SV/Z-A game data stays private on D:; nothing from it goes into the workspace or Git.

- Never edit or re-save an existing .pc-work generator/runtime/runner script in place (W21_*, W12_*, W4_*, VH_*, VP_*, VX_*, run_*; anything you did not create in this task): frozen native test bases hash them, and one changed byte (even a dropped BOM) makes every test refuse to launch (2026-12-03: W21_runtime.py). Put changes in your own new file, or deliver a .patch plus an apply script, NOT applied; the lead applies it.

- Spec conversion (VP_convert.py --for-spec) replays the old mount: ~10 min and heavy disk each. One at a time per helper, never in parallel lanes or batches, and only for a spec the lead asked you to make launchable. Never run a spec's own command directly. 2026-12-03: a game process appeared while conversion lanes ran and the lead's test slot deferred its run.

## Final reply
- â‰¤ 5 lines: what changed, where, what's unverified.

- 2026-12-02 14:31: a resumed thread failed again within seconds with the same 121-byte 400 while other threads recovered; small request (2.7 KB), so it is not context size. QR flags it as a "repeat-thread pattern". A thread whose resume fails twice is treated as a broken session: start a NEW task with the same brief, telling it to read progress-<TASK>.txt first.

## Shared store and links (added 2026-12-04 after an incident)
- Never write, move or delete anything under `D:/Games/Paldea/shared-build/` (the store all runs mount), nor under any run folder you did not create.
- Many folders are JUNCTIONS into that store (`data/mods/*` of a run, per-copy "view" folders, `-inst` links). A recursive delete or move that follows a junction deletes the store's files. Before any cleanup: test each directory with a junction check and remove the LINK only (os.rmdir / `VP_junction` helpers), never `shutil.rmtree`, `rm -rf` or `Remove-Item -Recurse` on a tree that can contain links.
- Scratch and test output goes under `D:/Games/Paldea/temp/<your-id>/` in real folders you created in the same script.
- If you break something shared, write `INCIDENT` in your progress log and tell the lead at once, before trying to repair it.
