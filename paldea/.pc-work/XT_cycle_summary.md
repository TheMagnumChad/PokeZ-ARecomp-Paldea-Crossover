# Paldea's day/night cycle when it is done

This is a design preview, not something seen in game yet. The strip below is an offline approximation built from Scarlet/Violet's own lighting data.

![cycle strip](D:/Games/Paldea/temp/xt/xt-cycle-strip.png)

**What changes for you.** In Paldea there is no "A new day is dawning!" or Battle Zone cutscene. The light simply changes, minute by minute, the way it does in Scarlet/Violet. Lumiose keeps its own cutscenes and Battle Zone nights.

**What the strip uses.** Sky, sun and moon, ambient light, fog and colour grading are Violet's own values. Window and lighthouse timings come from Violet's own animation clips.

**Clock speed.** A full day takes 24 real minutes (Z-A's speed), unless you choose Scarlet/Violet's slower pace. That pace is still being measured.

| Time | Sky | Light on the ground | Windows and lights | What spawns differently |
|---|---|---|---|---|
| 06:00 | Grey-blue dawn, fading stars, pink haze on the horizon | Cool, soft sunrise light | Lighthouse beam just switching off; house glass still lit | Inland day birds (Starly, Sunkern) are out from 04:00 |
| 09:00 | Clear blue | Full, slightly warm sun; neutral shadows (no navy) | Everything dark | — |
| 12:00 | Clear blue | Brightest sun | Dark | — |
| 15:00 | Clear blue | Same as noon | Dark | Murkrow starts appearing inland from 16:00 |
| 18:00 | Still blue, horizon turning pink | Sun goes golden and lower | Windows begin to glow from about 18:10 | — |
| 19:30 | Deep blue-black, stars appearing | Bright blue moonlight; Scarlet/Violet nights are not dark | House stained glass fully lit; lighthouse beam on | Last half hour of daytime spawns |
| 21:00 | Night sky, most stars | Moonlit blue; characters and Pokémon easy to read | Lit | Night-only Pokémon inland: Misdreavus, Gastly (and Murkrow); Starly and Sunkern gone |
| 00:00 | Night | Moonlit blue | Lit | Same as 21:00 |
| 03:00 | Night, stars fading | Moonlit blue | Lit | Same; day birds return at 04:00 |

**Weather** follows Scarlet/Violet's own schedule: on the mainland mostly sunny (75%), sometimes cloudy (20%), rarely rain (4%) or storm (1%), each spell lasting 40–100 in-game minutes. The desert and the snowy north have their own tables, as do Kitakami and Blueberry. This needs one switch on the test runner, which is being added.

**Wild Pokémon by the beach and the path to your house** are all-day species in Scarlet/Violet's data:
- On and near the water: Wingull, Buizel, Magikarp, Arrokuda.
- On land: Lechonk, Tarountula, Hoppip, Fletchling, Scatterbug, Pawmi, at levels 2–4.
- Fletchling always comes in a group, and Hoppip sometimes does.

Time of day only matters a little inland: the hill about 300 m north-west of Cabo Poco is the nearest spot where night-only Misdreavus and Gastly appear. Across Paldea, 9 species are night-only and 12 are day-only. Night-only examples: Gastly, Misdreavus, Umbreon, Mismagius, Shuppet, Venomoth, Midnight Lycanroc. Day-only examples: Sunkern, Ralts, Starly, Espeon, Gallade, Midday Lycanroc.

**Optional night boost.** If nights look too dark in game, a "brighter nights" variant raises the ambient light from 20:00 to 04:00 and adds a faint moonlight tint.

Still to confirm in game: that the cutscene is gone (it needs the next host build); the light and window timing in real captures; wild Pokémon on the test route, which needs runner switches being added now; the weather run; and Scarlet/Violet's exact clock speed.
