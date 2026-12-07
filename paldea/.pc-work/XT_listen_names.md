# Listening test: naming SV's unnamed background sounds (one visit to Cabo Poco)

SV has 15 background sounds whose names we can't read from the game data. This test lets you name them by ear. Each one
plays when you step onto its own small spot on the beach.

**Setup (helpers):** mount `xt-sv-audio-stage2`, then `xt-sv-audio-names`, then `xt-bkc-90h5-xt2` last. The Stage 2 bank
must have been built first (slot job `xt-sv-bank-stage2`).

**What to do:**
1. Travel to Cabo Poco. You land on the court.
2. Walk **east** (straight along the beach, the sea on one side) in a straight line. Every **8 steps' worth (8 m)** there
   is a new spot. The first spot is 16 m from the court.
3. Stop on each spot for about 20 seconds. The sound changes when you step onto a spot. It keeps playing until you
   reach the next one.
4. For each spot, write one or two words, for example "seagulls", "busy street", "wind on rocks", "silence", "cave drips"
   or "music box".

| Spot | Distance from court | What it is |
|---|---|---|
| 0 | 16 m | **Reference:** Cabo Poco's own sea sound. You should already know it. |
| 1 | 24 m | unnamed 1 (we expect **silence**: SV's data has no sound for it) |
| 2 | 32 m | unnamed 2 |
| 3, 4, 5 | 40 / 48 / 56 m | unnamed 3-5. Their names are numbered, so they probably belong together (for example three parts of one town or one cave) |
| 6 to 15 | 64 m to 136 m, every 8 m | unnamed 6-15 |

Exact spot positions: `D:/Games/Paldea/temp/xt/r26-names-row.tsv`.

**If it goes wrong:**
- **Everything is silent, including spot 0:** stop. The bank did not load. Helpers check the read log.
- **Spot 0 works but a spot sounds the same as the one before it:** note the spot number. Either that state is the same
  sound, or the spot didn't trigger.
- **You hear sounds doubling or restarting every few steps:** note where.

Walking back toward the court doesn't switch back to the sea sound until you step on spot 0 again.
