# Pokémon Legends Paldea — project scope for Claude

Claude leads the project. This brief captures the scope as of November 29, 2026. `CHATGPT-TASKS.md` owns assignments and the shared test-window handoff. `CLAUDE-CHECKPOINT.md` and `PC-CURRENT.json` carry implementation status and receipts.

## 1. Original goal and definition of done

Build one playable, offline Scarlet/Violet and Legends: Z-A crossover through the custom launcher, using **the native Z-A runtime for both campaigns**. Start a new file in Violet's story. From the first playable moment in Paldea, the player uses Z-A's movement and gameplay systems. Continue through Violet's campaign, unlock travel through the real Treasure Hunt milestone, play Z-A's original opening on the first Lumiose trip, and move between the campaigns while preserving both stories.

One shared player profile carries the Z-A avatar, name, appearance, fitted clothing, party, Pokémon data and forms, inventory, and progression. Each campaign retains its own story and travel unlocks. A normal Save and fresh Continue restore the actual region, area, player state, and both campaigns. Separate launcher entries and profiles are development milestones on the way to this experience.

## 2. World, campaign, avatar, and mount

- Port the original Violet story and playable world into Z-A. Start at the actual beginning, including the home and bedroom, original opening events, and early outdoor route. Carry the story through Mesagoza and the Academy to the original Treasure Hunt free-roam unlock, then retain the rest of the campaign and its event gates. Keep the original Z-A campaign and its native opening, progression, and locations playable.
- Register Paldea as its own world alongside Lumiose, in the style of adding a separate DLC region. Give areas their own scene identities, loading, collision, entry points, movement, doors, NPCs, lighting, and save locations. The Academy is in Mesagoza. Hotel Z remains Hotel Z, with its original rooms and travel routes. Import the remaining Paldea locations, including outdoor routes and towns. Treat Kitakami and the Blueberry Academy/Terarium as separate maps when their content and unlocks are ready.
- Use the Z-A player model throughout. Fit **all SV clothing** to it, including the wardrobe and accessories used during the story. Keep player customization across both campaigns. Validate animated fit in gameplay and the wardrobe, including changes of body, pose, and clothing combinations supported by the project. A private uniform fit is one checkpoint.
- Bring over the SV story mount, native riding animations, and the travel modes as the story unlocks them. Verify mounting, dismounting, movement, transitions, and persistence on the shared avatar in the Z-A-hosted Paldea world. Preserve Z-A's original mobility in Lumiose.

## 3. Academy, station, and travel between campaigns

**Academy visuals and residents.** Use the improved independent Uva Academy lobby on arrival and Continue. Restore the reception desk, receptionist, banners and crests, kiosk screens, and the approved Driver. Match the original lobby's warm brick, slate-and-orange floor, readable whites, and soft fixtures. Keep the windows responsive to day and night. Check forward and wide views for haze, blown highlights, and the harsh right fixture. The receptionist staffs the desk. The designated Driver owns the travel conversation.

**Academy → Lumiose.** The offer opens only after the original Treasure Hunt grants full open-world access. Only the designated Academy Driver gets the custom behavior. Preserve the shared message rows and verify an independent stock Driver, including one that uses the same template. The table uses the latest dialogue recorded by Claude.

| Interaction | Required result |
|---|---|
| Overhead bubble | “Need a ride?” |
| Talk | “\[Player Name\]? Are you ready to go to the train station?” using the active player's name |
| Yes | “My cab is outside!” Then travel directly to Gare de Lumiose. The first trip starts the native Z-A train-station opening. Later visits preserve Z-A progress. |
| No | “Well I won't wait all day!” Dialogue closes and control returns in the Academy lobby. |

The **Yes/No** choice is sufficient. The final flow has no destination submenu, map navigation, extra consent, fare prompt, or random taxi chatter. Verify Save and fresh Continue after both outcomes, including the Driver's availability on reload.

**Lumiose → Academy.** The project’s Station Driver uses this two-line prompt.

> A train bound for Paldea waits at the platform.  
> Leave Lumiose city?

**Stay** leaves the player in Lumiose. The first **“Adieu, Lumiose!”** plays the original train boarding, fades to black, loads the polished independent Academy, and fades back in with the player standing in the staffed lobby and in control. Cut the second warning, map navigation, bench wake-up, and lingering suitcase. Check the native area and location label, movement, same-party Save, and fresh Continue. Then verify the round trip through the Academy Driver with both campaigns' progression intact. Regional map travel stays local, and the explicit story transfer connects the regions.

## 4. Native map and regional fast travel

- Open the map in the region the player actually occupies. In Paldea, show Violet's original geography and the correct unlocked destinations. In Lumiose, show the original Lumiose map and its own destinations. Train arrival updates the default to the actual destination region.
- Allow controller browsing between available regions while the native map is open. The tested private input is **L**, consumed only inside the map. Opening, closing, reopening, panning, zooming, and menus must work on the normal game path without a test-frame window or a keyboard-only control. Preserve native controls and **F1** settings. Browsing a different region does not enable its locked destinations or replace the interregion trip.
- Project the actual live player position onto the proper atlas. Pins and destinations must stay aligned through pan and zoom. Verify field and interior map openings, both directions of manual switching, and same-region travel and Save/Continue. Keep stock Gare and Hotel Z entries intact. Extend the same model to Kitakami and Blueberry as those areas become playable and unlock.

## 5. Native Z-A gameplay in Paldea

**Wild spawns and capture.** Use original Violet position and encounter conditions to select species, form, and placement. The active Z-A world must create genuine live actors with appropriate models, animations, and behavior. Use normal Z-A aiming, target lock, thrown balls, capture eligibility and odds, and battle interactions. A catch uses the native inventory, registration, party or storage, experience, and save systems. The first integrated milestone is an eligible, naturally spawned Fletchling near Poco Path Lighthouse, followed by a real catch and fresh Continue. Then expand location and species coverage. The guaranteed short-range catches and native Lumiose Fletchling catch each prove a part of the system.

**Real-time battling.** Convert the SV campaign's wild and trainer battles to Z-A's real-time encounters. Preserve each trainer's placement, encounter and story triggers, teams, court layout where applicable, win/loss outcomes, rewards, and progression. Preserve native move timing, cooldown, damage, status, and player/Pokémon control. Cover stock and Compass trainers, including double layouts where the original content requires them. Verifying a stock Z-A battle does not establish a Paldea trainer conversion.

**Party-menu evolution.** Keep an eligible **Evolve** action in the party menu. Use the native evolution flow with eligibility, confirmation, cancellation, retry, and persistence of the correct species and form. Verify the standard level path and expand to the applicable condition-specific paths. A historical native prototype verified a level-based case. The unified launcher must prove it in the shared profile.

## 6. Combined Scarlet/Violet roster and Pokémon Compass

- Make both editions' wild encounters available in one Paldea roster. Keep each eligible row once when either edition is enabled, preserving species, forms, point placement, biome, time, level, and progression restrictions. Reconcile base Paldea, Kitakami, and Blueberry. Validate fixed and scripted encounters separately. Handle Pokémon whose personal data, visuals, or motions have no compatible original Z-A entry.
- Use the supplied local Violet-only Compass Standalone 2.1.1.1 archive. Verify compatibility with **Violet 4.0.0** and the **Z-A 2.0.2** host. Its matching species table layouts are a confirmed data lead. Broader resource, script, executable-plugin, and fresh-save requirements still need verification against the actual supplied release.
- Track each requested Compass feature as its own deliverable. The list includes spawn tables, additional trainers and progression, Pokédex integration, new fixed encounters, wild Pokémon in towns, overworld event encounter overhauls, the improved map, better gliding, Synchro Machine improvements, modified gift and trade Pokémon, additional taxi calling locations, improved Blueberry mission rewards, and lower League Club Room board costs.
- After the Blueberry Academy Synchro Machine unlock, hold D-pad Up with a party Pokémon already out in the wild to take direct control. The camera follows the Pokémon, and Z-A's real-time targeting, moves, cooldowns, damage and status apply to it. Press D-pad Down to return to the trainer. Trainer battles block entry and end any active Synchro before the battle starts. See the [Synchro battle notes](.pc-work/E_compass_matrix.md#synchro-battles).
- Preserve **Spewpa form 18 → Fancy Pattern Vivillon form 18**. The restored staged roster retains all **583** stock species/form keys and totals **701** eligible keys with Compass additions. Native Violet read the restored source bytes. The production Z-A consumer, form-specific live spawning, catch, evolution, and Save/Continue remain separate acceptance checks.

## 7. Shared meter, continuous time, and later raids

**Mega Evolution and Terastallization.** Keep one native Z-A energy meter and the native cost of Plus Moves. At full charge, use the original Mega action if the active Pokémon has a compatible Mega Stone and satisfies the native eligibility check. Otherwise the full-meter action is Terastallization. The prompt and actual action must update together when the Pokémon or held item changes. Tera drains the same meter at exactly half the Mega rate under otherwise identical conditions, yielding twice the passive duration. Verify both eligible transformations, stone and species edge cases, partial charge, Plus Move spending, and equal-start drain timing.

**Continuous world time.** Use Violet-style dawn, day, dusk, and night in both regions. Blend lighting in the field and remove ordinary Z-A phase-change cutscenes while keeping player control and position. Use the same running clock and active region weather for field lighting, newly selected encounters, and phase-dependent events. Let existing encounters turn over naturally. Verify all four phases and ordinary movement through dawn and dusk, with encounter selection following the corresponding conditions.

**Later raid conversion.** Adapt Violet Tera Raids to the native Z-A Rogue Mega battle flow, with fewer active raid sites and a smaller Pokémon pool. Sites, frequency, and the pool are open design choices for that phase.

## 8. Launcher, saves, and release gates

- Use the existing crossover launcher and its local setup, config, and log routes. Preserve controller navigation and F1 settings. Keep the working **Recompile both games** action and development Play routes until the unified route is ready. Put private integration behind its explicit local config for testing. The final normal Play path should reach the complete shared experience without debug modes, private test labels, scripted input, or a switch to the other game's runtime.
- Verify a clean local setup, fresh start, both travel directions and branches, story unlocks, fresh Continue in each region, and shared trainer, Pokémon, inventory, location, and progression state. Cover ordinary play, including repeated trips and reopening the map. Use private profiles and original inputs for test controls. Generated code, game content, and saves stay outside launcher distribution and Git.
- Continue offline under `AGENTS.md`, `PC-OFFLINE.json`, and `OFFLINE.md`. Claude owns the test window unless `CHATGPT-TASKS.md` grants a turn. Use the ordinary shared lock and hidden, muted scripted tests on private copies. The user's live desktop, saves, installation, settings, and other work stay untouched.

## 9. How to turn this scope into tasks

1. **Close the playable round trip first.** A private first-Adieu return to the independent Academy and a later staffed-lobby train run with authenticated same-party Save are established. Private Driver runs show the custom text, a working No branch, and a Yes route that can arrive at the Gare taxi stop. Finish the single-choice path, designated-placement isolation, cold Continue, real Treasure Hunt gate, and native first-entry opening. Run the complete round trip through the intended launcher profile. Use the latest `CLAUDE-CHECKPOINT.md` for the exact boundaries.
2. **Follow the user's post-Academy priority.** Finish the region-aware map and fast travel, then the live native Paldea catch, then real-time Paldea trainer battles. The current private map preview proves the live-scene default and L switching in both regions. The production renderer lifecycle, proper pin, and real use are pending. Poco travel and private reload are established, while the live Poco spawn provider is still empty. Keep a separate workstream for importing more playable locations and preserving story continuity.
3. **Expand the gameplay and content as the first cases pass.** Track complete story coverage, wardrobe and mount, roster and evolution, each Compass feature, Mega/Tera, day/night, and later raid conversion as explicit deliverables. Give each task an owner, a dependency, the player-visible completion check, and the relevant evidence. Private proof, synthetic checks, mounted bytes, and normal launcher gameplay are different milestones. Mark the earliest verified one accurately.

`CHATGPT-TASKS.md` currently assigns four bounded support items covering launcher integration code, windowless map and pin design, the Poco spawn producer, and the roster consumer/lineage. They support the bigger plan without replacing the rest of the task list.

## Source records

- `WORLD-INTEGRATION.md` and `PC-CURRENT.json` (`objective` and `paldea_integration_scope`) carry the original product requirements and technical evidence.
- `CLAUDE-CHECKPOINT.md` carries newer decisions on exact Driver dialogue, Academy staffing, region controls, and the latest private results. `CLAUDE-HANDOFF.md` preserves the earlier workstream checkpoints.
- `PLAYABLE-LAUNCHER.md`, `PLAYABLE-NATIVE.md`, and `PLAYABLE-CAPTURE.md` describe the launcher and intermediate prototypes. The cached launcher checkout is `D:/Games/Paldea/PokeZ-ARecomp-Paldea-Crossover`. Use the user-supplied Lumiose Toolkit locally where it helps.
