# XW: the install after first play (r21 item 3; design + runner side, no host changes, 2026-12-04)

**In plain words.** The first launch installs only the start area: Cabo Poco, the tiles around it, the first Pokémon, the
opening cast, every data table and a low-detail view of the whole map. Everything else keeps building afterwards.
That happens only while the game is closed, so it never costs frames. New areas appear the next time Play is pressed.

## How it runs
- After first play, the launcher starts `XW_install_parallel.py install --xw-background [owned-copy args]` (the full
  plan, no `--xw-plan`, `--resume`). It is one resident process, not a service, and it stops when the job is done.
- **While lasrecomp.exe runs: paused** (default). It checks before each step start (every 30 s while waiting). Steps
  already running finish their current child; most are minutes long, and world parts are ~55 s each. Why pausing is
  the default:
  1. The frame-rate target comes first.
  2. Not every generator writes by temp-and-rename yet. W4 world parts and grass do; the others write in place. With
     hard-linked composed overlays, an in-place write could change a file the running game has open.
- **Opt-in while playing** (`XW_BG_WHILE_PLAYING=1`), for when (2) is linted clean:
  - idle priority class, on the top quarter of the logical CPUs (4 of 16 here; children inherit both);
  - at most 2 steps at once, and world parts one at a time;
  - the game's own threads keep the other 12 CPUs at normal priority.
  - Disk: no explicit cap. Idle class plus 2 jobs keeps the write rate to that of one generator (worst seen: W12 -02
    at ~5 GB over 14 min). Measure it with a sampler run before enabling: 125-style run, game plus background.
- **Game closed:** below-normal priority, all CPUs, the normal job and RAM limits.
- **Order:** `background_order` in XW_firstplay_steps.json:
  1. the remaining tiles, nearest to Cabo Poco first;
  2. the other species (`XW_w12_merge.py port` for the rest, then a re-merge of all parts; files are hard links,
     so the re-merge is cheap);
  3. cities and interiors;
  4. optional systems;
  5. Area Zero;
  6. DLC.

## How finished regions appear (the same seal as today)
- The first-play steps' receipts carry a `|xw-plan` fingerprint, so the full plan treats them as stale. It reruns them
  over all tiles, and the generators' own resumable parts skip the tiles already built.
- Publishing is the existing `publish_handoff` (sealed receipts, `BH_stack.compose` verifies them at the next Play),
  and is never done under a running game. If the game is running when the plan finishes, the runner emits
  `publish-deferred`, and the launcher runs `W21_install.py runtime-handoff` before the next Play. The running game
  keeps its old stack, exactly like the game-code tiers.
- A partial publish (first play) marks the steps not built yet as inactive to the handoff. `check_coverage` still
  sees every step id; `runtime_outputs` skips them as it skips opt-in steps today. Unverified: whether the handoff
  body needs a role from a step not built yet. A fixture handoff with the first-play plan shows it.

## Edge of the installed area (proposal, not built)
- An invisible wall on the outer edge of the installed tiles, plus a one-line notice: "This area is still being
  prepared (N%)". The map greys the tiles that are not installed yet.
- Beyond the wall, the player sees the low-detail horizon. Those tiles have no ground colliders, so walking onto
  them must stay impossible.
- The wall is collider-only. It is a host or world-scene addition that someone must design: an outer ring of block
  colliders written by the stage when `W4_ONLY_TILES` is set.
