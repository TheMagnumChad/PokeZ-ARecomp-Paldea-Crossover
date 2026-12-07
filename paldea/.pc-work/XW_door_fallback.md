# XW: the player reaches the front door before outdoors is ready (design, not applied)

Why it will happen: ready-for-outdoors is est 34 min here (26 at full speed behind the game) and 69 min on 8 threads / 16 GB
(47 at full speed) (`XW_firstplay_estimate.py --boot`), while the indoor hold is ~1.5-2 min for a fast skipper and ~4-7 min
typical. So the door case is the normal case today, not an edge case. Never a hang, never a black screen.

## At the door (in game)
1. The door is a load transition (house -> p1 field). Before the transition the host checks one file:
   `<install>/progress.json` (the runner's Progress file, `--progress-file`), field `outdoors_ready`.
2. Not ready: the transition does not start. The game shows a small notice in the stock message box (same path as the
   house's own "you can't go out yet" lines), e.g. "Paldea is still being prepared: 63% - about 12 min. You can
   look around the house or save and quit; the game will tell you when it is ready." The player stays indoors, in control.
   - Percent and minutes are real: remaining steps x their measured/bounded seconds (the estimator's table), corrected by
     the runner's own observed rate (elapsed / estimated for the steps already done). Shown as "about N min", rounded up.
   - If the runner has stopped (no progress line for 2 min, or a failed step): "Preparing Paldea has stopped. Open the
     launcher to resume." Still no hang.
3. Ready: the runner writes the seal (`LARECOMP_CONTENT_SWAP` file). On the next save commit the host reboots in place
   (`XW_content_swap.patch`); the player continues from that save, outdoors content mounted, and walks out the door.
   Without the patch: the notice says "Ready - save and restart to go outside" (the launcher restarts the game).

## Launcher, meanwhile
- A strip under Play: "Playing. Preparing the rest of Paldea behind the game: step 14/38, about 12 min" (same progress
  file and the same estimate), and "Paused while the game recompiles" during lasrecomp (XW_install_parallel --xw-background).
- Closing the game: the runner switches to full speed (all threads) and the strip says so; reopening resumes play.
- Never blocks Play; never shows a bare spinner without a number.

## Smallest host change (later, after the swap patch is proven)
- A qa_ hook on the house-door warp: read progress.json; not ready -> show the notice message id and cancel the warp.
  Needs the door's event id (MA_house / ce-doors data) and one message label; static design only here.
- Fallback if the warp cannot be cancelled cleanly: place an invisible blocker NPC on the door tile whose talk event
  shows the notice (data only, no host change), removed by the content swap.

## Proof spec idea
Hidden QA run, private save at the house interior, progress.json stub with outdoors_ready=false and an estimate; scripted
input walks to the door: expect the notice text in the message log and the player still in the house map; flip the stub
and touch the swap file, save: expect "[swap]", "[reboot] requested", then outdoors on the next door use.
