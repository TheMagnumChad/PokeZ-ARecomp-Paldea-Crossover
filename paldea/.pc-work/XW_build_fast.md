# XW: first play in 1-3 minutes, full speed after (game-library build; static, 2026-12-04). "(inf)" = inference.
Requirement (user): 10 minutes before playing is a HARD cap on any supported PC; the goal is far below; in-game speed must
end equal to the fully optimised build. Read: runtime/gamebuild.c, build_cache.cpp, main.c, ui/launcher.mm, gamelib.c,
dispatch.c, Makefile, tools/gen.py; unified-za-host-01 (build log, launcher.log, 1,467 objects' times: XW_build_timeline.py).

## 1. Where the time goes today
- This PC: Ryzen 7 7800X3D, 8 cores / 16 threads, 31.2 GB RAM (build.log line 1).
- Job rule, player: min(logical CPUs, RAM GB - 2) (launcher.mm 1122) = 16 here; 8C/16T/16 GB -> 14. Our pipeline's
  `--build-game` is a fixed 4 (main.c 336). The #116 note: clang crashed at 12 jobs on 16 GB; a crashed file gets two
  more tries at half the jobs (gamebuild.c 786-808).
- Stock build (4 jobs): 1,165 objects compiled, 302 reused (sdk generation cached), 590 s from start to the last
  object, link + rest 6 s. Estimated compile CPU ~2,100 s (2,346 s minus ~240 s of the first four slots waiting on the
  generator). Giants (444 single-function objects) ~27% of it, at -O0.
- Serial parts: the generator (python tools/gen.py, one process per module, main + sdk, streaming chunk files), then the
  link (6 s). Generator time is NOT logged anywhere: the biggest unknown (first chunk after ~59 s; inf 3-6 min for main).
- All giants at -O1 (the queued build): wall time is at least the slowest giant (10 min alone on 2.0.0 per the code note)
  -> breaks the cap by itself. That is why they were special-cased: compile cost grows faster than function size.
- Estimates at the player's job count (inf): stock policy, compile ~130-200 s on 16 jobs, ~200-260 s on 14 jobs of an
  8-core; first play = max(generator, compile) + link: ~4-6 min here, ~5-8 min on 8C/16 GB. Under the cap, not near 1-3.

## 2. Options, ranked by time to first play (this PC / 8C-16GB; inf until measured)
| # | option | first play | full speed when | lost | effort (ours) | risk |
|---|---|---|---|---|---|---|
| A | Profile tier: chunks holding profile-hot functions (and hot giants) at -O1, everything else at -O0; the rest at -O1 in the background at low priority, swapped in on the next launch | ~1.5-3 / ~2.5-4 min (generator-bound) | at once for hot code (inf: the game thread spends ~all its time in it); everything after the background build (~5-10 / 10-20 min of play) | nothing at the end | gamebuild.c tiers + profile data + loader choice of the newer library: ~300-500 lines, 4-6 build cycles | the profile must cover what players run: verify with the sampler (vhn-125*); mismatch falls back |
| B | Generator in parallel (N processes over chunk ranges) and the generation cache kept (it is) | cuts the floor of A by ~N (inf) | - | nothing | gen.py + gamebuild.c start N generators: ~100-200 lines, 2-3 cycles | chunk numbering / tables must stay deterministic |
| C | Job rule, largest-first scheduling, per-level giant stems (XW_gamebuild_fast.patch, written) | removes the late-giant tail; our pipeline 4 -> 16 jobs | - | nothing | written: 2 files, ~60 lines, 1 cycle | low |
| D | Split giants in the generator (regions as tail-called functions) | lets every giant be -O1 at normal cost | - | nothing | gen.py: large, 6+ cycles | high (control flow across splits) |
| E | Finer cache: per-level stems (in C); game update = most chunks change anyway (addresses in the text) | updates rebuild changed chunks only | - | - | in C | low |
| F | Flags: -g0 already, no LTO, link 6 s; zig/clang same LLVM. Possible: cap expensive -O1 passes for giants only if measured equal | small (inf) | - | maybe speed | 1 line + measurement | medium |
- Live swap (instead of next launch): the library's internal calls are direct C calls and every thread's stack holds its
  code, so the old library can't go. Each function has a 5-byte patchable entry (gen.py FN_ATTR) that could jump to the
  new one, but writing it while other cores execute it is cross-modifying code: not without stopping all guest threads.
  Next launch (the loader's candidate list, gamelib.c 163-195) is the safe swap.
- Profile as data: a list of guest function addresses (and counts) for one game build ID. Numbers about the layout of
  the player's own executable, no code bytes or assets: my reading is it is not game content; the user decides. Keyed by
  the main build ID; any mismatch -> no profile: first play all -O0 (fast, slower in game) and the full -O1 build in
  the background.

## 3. Recommendation
A + B + C. C first (written, right regardless). Then the generator's time (C logs it) decides how much B is needed for
1-3 minutes; A makes the first session near full speed. Player experience: first launch plays in ~1.5-4 min, hot code
optimised from the start, the remaining optimisation finishing in the background, used from the next launch.

## 4. Measurement on our side
- The queued giant-O1 build (stock host, 4 jobs) logs no per-object times, and no switch adds them. Nothing to change
  before it starts: afterwards, XW_build_timeline.py D:/.../private/unified-za-host-02g gives per-object compile times
  from the objects' end times (the giants' tail is exact). It runs at 4 jobs, so it is the worst case, not a player number.
- Next, a host label with XW_gamebuild_fast.patch, then three timed builds (fresh folders, XW_build_giant_o1.py shape):
  stock policy, all giants -O1, and an all -O0 tier. The all -O0 tier needs a switch the tier patch adds; today only
  single-function files can be pushed to -O0. Read: "[gamebuild] generated ..." (generator time), compile-times.tsv,
  "done in".
- Sampler runs (vhn-125w/x/t/u) give the per-function time that the profile tier needs.
Not checked: the generator's real time; -O0 vs -O1 compile cost per chunk (inf 3-5x); background build time while playing.
