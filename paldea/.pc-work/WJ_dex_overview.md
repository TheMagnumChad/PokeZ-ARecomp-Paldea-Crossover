# The Pokédex in the finished port
## The views
Press X to switch between Pokédexes. Each one unlocks when you reach its place in the story.

1. **Paldea** (from the start): Pokémon 1 to 400 in Scarlet/Violet's own order and numbers.
2. **Lumiose** (when you reach Lumiose): Legends Z-A's own list, unchanged.
3. **Kitakami** (when you arrive there): 1 to 200 in SV's Kitakami order.
4. **Blueberry** (when you arrive there): 1 to 243 in SV's Blueberry order.
5. **Hyperspace** (when the Hyperspace DLC starts): Z-A's own DLC list, unchanged.
6. **National** (always open): every Pokémon in the game at its national number, 845 in all. Pokémon the game doesn't have are simply skipped, so the numbers jump (for example 9 Blastoise, then 13 Weedle). The three new paradox Pokémon come last, as 1026 to 1028, in the order you're asked to confirm.

There is also the **Mega Evolution Pokédex** (press R), with Z-A's 93 Megas plus Mega Flygon as #94.
## What each entry shows
- Seen Pokémon show their picture and number; unseen ones show "?" with their number, as in stock Z-A.
- Each entry has SV's own text, category, height and weight for that Pokémon.
- **Forms live inside their species' entry.** Press "−" on the entry page to switch forms, for example Paldean Wooper inside Wooper, or Alolan, Hisuian and Paldean forms.
- Mosslax shows inside Snorlax's entry, and Decorator Smeargle inside Smeargle's.
- Mega forms are not on the normal entry page. They are in the Mega Evolution Pokédex, exactly as in Z-A.
- **Habitat (+):** Paldea, Kitakami and Blueberry Pokémon show where they live in words ("Near Los Platos, South Province (Area Two)"). Pokémon that only come out by day or by night also get Z-A's own "Seen only during the day." or "Seen only at night."
## Compass's extra Pokémon
Compass adds 30 Pokémon to Paldea's wild that have no Paldea number, such as Charmander, Cyndaquil and Oshawott. You can catch them in Paldea; they appear in the National view and in any regional dex that does number them. The same goes for Kitakami (6, such as Turtwig) and Blueberry (4, such as Pikachu).
## Rewards
Taken from Violet's own data, not from memory:
- The Pokédex gives an item every 10 Pokémon you catch: Paldea 10 to 400, Kitakami 90 to 200, Blueberry 90 to 240. These are balls, stones, Exp. Candies and the like.
- Completing Paldea: Shiny Charm from Mr. Jacq.
- Completing Kitakami: Glimmering Charm.
- Completing Blueberry: Mark Charm.
- In the port these will come from Mr. Jacq and the other teachers, once the story work places them.
## Still blank or waiting
- **Ten forms have no entry text in either game:** nine Hisuian forms (Growlithe, Arcanine, Voltorb, Electrode, Sneasel, Lilligant, Zorua, Zoroark, Braviary) and Own Tempo Rockruff. Their pages stay blank until you choose: blank, the normal form's text, or something else.
- The title page names PALDEA, KITAKAMI, BLUEBERRY and NATIONAL in English only; other languages still need their own words.
- No habitat map yet, only the text line.
- Eight reward items don't exist in Z-A yet (PP Up, PP Max, Stardust, Star Piece, Comet Shard, Ability Capsule, Ability Patch, Mark Charm).
## What needs a new game build (host) to work
- Correct numbers per Pokédex, the National view and the per-view "complete" crowns and titles. These are packaged as host label mh-76; it still has to be built and tested.
- Mosslax and Decorator Smeargle inside their entries: the small "form count" fix, waiting for a host label.
- Habitat text in the SV Pokédexes: the existing habitat switch, plus mounting the new habitat layer.
- Reward hand-outs: a step that notices "you've caught N" and tells the story system, plus the teachers in place.
