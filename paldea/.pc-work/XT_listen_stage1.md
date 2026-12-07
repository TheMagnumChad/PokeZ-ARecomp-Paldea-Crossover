# Listening test: SV background sounds in Paldea (Stage 1)

**Start:** double-click `Play Paldea SV Sounds.cmd`. It is the same session as `Play Paldea Teaser.cmd`, with SV's
background sounds added.
- It refuses while a test holds the slot.
- It also refuses until the SV sound bank has been built.

**Before you travel (Lumiose):** listen for Lumiose's usual street background. If you hear it, the game's background
sound channel is working.

**Then travel to Cabo Poco.** Press + for the map, then Y, then pick Cabo Poco. You land on the court, which is inside an
"ocean" zone.

| Where | What you should hear (SV's own background, under the music) |
|---|---|
| Cabo Poco court and beach | sea and shore: waves (a loop about 50 s long) |
| Poco Path / South Province Area One | open grassland (about 22 s loop) |
| Los Platos | "field" (about 34 s loop) |
| Mesagoza | city murmur (about 9 s loop) |

A change should fade over a few seconds as you walk from one place to the next.

**If Cabo Poco is silent,** note the time and quit normally (don't kill the window). Helpers then read
`private/unified-za-qa/<session>/romfs-reads.log`:
- **No `PALDEA_ENV.bnk` line:** the bank was not loaded. The startup list was ignored, so a host change is needed.
- **Bank read in full, still silent:** the bank loaded but the zone's event was not posted, or the bed is not routed.
  The Wwise trace tells which.
- **Lumiose was silent too:** the background channel itself is muted. That is not an SV problem.

Tell us anything odd: sounds doubling, restarting every few steps, or wrong places (for example, sea sounds on the grass).
