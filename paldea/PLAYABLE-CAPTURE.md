The later private prototype adds native party-menu evolution. [PLAYABLE-NATIVE.md](<C:/Users/sjbel/OneDrive/Documents/ChatGPT/Pokemon Legends Paldea/PLAYABLE-NATIVE.md>)

The first private capture prototype remains on disk. Its launcher expects the earlier game installations and currently stops at preflight because those paths were removed. [Play Capture Prototype.cmd](<D:/Games/Paldea/pc-agent-20261114/playable/capture-prototype-01/Play Capture Prototype.cmd>)

It uses a separate persistent copy of the advanced save with two party Pokémon and 14 Poké Balls. The original save and installed executable were verified unchanged. The launcher requires both existing installations and waits for no one: if another project owns the shared build/test slot, it refuses to start so you can try again later.

Near a Lechonk or Tarountula, hold **right mouse or Z**, then tap **Left Shift**. On a controller, use logical **ZL + B**, according to your configured layout. The prototype catches the nearest eligible supported Pokémon within short range, which can differ from the lock-on target. Leave a free party slot.

There is **one attempt per launch**. Get close before pressing the gesture. A preflight refusal leaves capture inactive until you restart. A successful catch is instant and guaranteed; it spends a real Poké Ball and stores the full native Pokémon with normal trainer details and Pokédex registration. It removes that exact wild instance.

Save normally: **Space** opens the menu, **R** opens Save, and **E** confirms. Wait for “You saved your progress!” before closing. The shared-slot session limit is **60 minutes**; save and close sooner. Progress stays in the prototype folder's `profile` directory.

The original field catch and a separate process reload passed: party count 3, ball count 13, 39 recorded fields matched, and the native Summary showed trainer details, moves, stats and encounter information. Automated tests use hidden, muted windows with scripted in-game input.

This prototype guarantees the catch and uses Violet's native inventory, party, Pokédex, and save services. Separate stock Z-A tests verify native aiming, ball flight, catch, experience, autosave, and Box 20 after fresh Continue in Lumiose. The integrated result still needs a live native Z-A wild Pokémon and completed catch in the separate Paldea region. [World integration evidence](<C:/Users/sjbel/OneDrive/Documents/ChatGPT/Pokemon Legends Paldea/WORLD-INTEGRATION.md>)
