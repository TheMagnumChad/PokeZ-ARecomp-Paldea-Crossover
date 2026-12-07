# W18: Chad's custom Pokémon (Claude W18 thread, 2026-11-29)

Chad sent six SV model mods (2026-11-29 ~21:55–22:05 UTC) and asked for them as separate entries, not replacements:

| Key | What | How it is placed | Model base / Z-A host |
|---|---|---|---|
| restless_sparks | **Restless Sparks**, paradox Raichu (Gorochu beta art) | new species in unused slot **883** | Violet Raichu folder + mod, host Z-A Raichu `pm0026_00_00` |
| gnawing_vines | **Gnawing Vines**, paradox Venusaur | new species, slot **882** | Violet Venusaur + mod, host Z-A Venusaur `pm0003_00_00` |
| rushing_currents | **Rushing Currents**, paradox Blastoise (mod is rigged on Avalugg's skeleton) | new species, slot **881** | Violet Avalugg `pm0751_00_00` + mod, host Z-A Avalugg; cry and move base from Blastoise |
| decorator_smeargle | **Decorator Smeargle**, rare visual variant | Smeargle **form 1** (`pm0235_00_31`), same data as Smeargle | W12's Smeargle host |
| mosslax | **Mosslax**, very rare Snorlax variant, Normal/Grass, Snorlax stats, Grass move pool | Snorlax **form 1** (`pm0143_00_31`) | W12's Snorlax host |
| mega_flygon | **Mega Flygon** + **Flygonite** (item 2686) | Flygon **form 1**, Mega flag (`pm0330_51_00`) | W12's Flygon host |

Slots 881–883 (Arctozolt/Dracovish/Arctovish) are in neither Z-A nor Violet. Paradox designs (all Protosynthesis, genderless, Undiscovered egg group, catch rate 30, BST 570): Restless Sparks Electric/Dark 85/125/80/95/75/110; Gnawing Vines Grass/Dragon 110/121/99/70/85/85; Rushing Currents Water/Electric 100/85/110/115/90/70 (typings per Chad 22:05 UTC; special-leaning cannons). Mega Flygon Ground/Dragon 80/140/100/100/90/110 (620), Sand Force. Full data incl. moves and dex text: `W18-CUSTOM-POKEMON.json` (edit there, then rerun).

Z-A move limits: the Z-A move table only allows its own move set, so moves Z-A lacks are dropped from the Z-A rows (listed per Pokémon in `custom-report-01.json` `dropped_moves`; e.g. Mosslax loses Rest/Yawn/Belly Drum, Restless Sparks loses Jaw Lock/Supercell Slam). Designed Alpha moves: Restless Sparks Wild Charge, Gnawing Vines Outrage, Rushing Currents Thunderbolt; if one is not a Z-A move, the strongest usable level-up move is used (see `custom-report-01.json` `alpha_move`).

## Tools (all in `.pc-work`, private outputs on D:)
- `W18_extract.py` (Tera Python): unpacks Violet's Raichu/Venusaur/Avalugg folders to `private/w18-paradox-fakemon/sv-base` (done).
- `W18_custom.py` (Blender Python): guest folder = Violet base folder + mod files, renamed to the target stem (same length) → toolkit `port_model` on the matching Z-A host; species/form rows, resource entries, size/movement rows, alpha moves, cries, names (11 languages, English text). Writes `private/w12/species-custom-01.json` (read by W16_behavior, W17_dex, W12_spawn_probe) and `private/w18-paradox-fakemon/custom-report-01.json`.
- `W18_mega.py` (Blender Python): megaevo_data, item_data, Mega Shard shop lineup, English item name/description and stand-in item icon for Flygonite. **Built on top of the player-tested Mega Delibird tables** (`MegaDelibird_PrivateMod_Live_05`), and copies Mega Delibird's 225-1 personal/catalog/size/movement rows into w12-sv-pokemon, so both Megas work together.
- `W18_icons.py`: real menu icons from each mod's own icon art (BC2 256px → BC7 160px via the toolkit's texconv; checked visually).
- Hooks added to other workstreams' scripts (marked "W18"): `W16_behavior.py` (custom slots take their host's record, forms their species' form-0 record), `W17_dex.py` (dex comment, category "Paradox Pokemon", per-language height/weight, form names; custom slots appended to the dex order), `W12_spawn_probe.py` (accepts `dev-form` tokens), `W12_mount.py --seal <names>`, and `W12_rebuild_all.ps1` (W18 steps run after every W12 port/remap: a full W12 port deletes the mod and would drop W18 otherwise).

## 2026-11-29 22:25 UTC incident and rerun
A W12 rebuild (started 22:20 UTC) failed at its first step: `W12_port.py`'s rmtree hit a file my seal was reading, so the mod was left partly deleted and the remaining steps ran on it. I reran the whole `W12_rebuild_all.ps1` (now including the W18 steps) at ~22:27 UTC. Use only the manifest hashes printed after the new `end` line in `private/w12/rebuild-03.log`.

## TR-W18-1 (queue for the lead after rebuild-03.log shows the new `end`)
- Fresh private QA data dir. Mount Mega Delibird's `MegaDelibird_PrivateMod_Live_05/romfs` first (only for its `pm0225_51_00` model folder and item icon 2685), then `W12_mount.mount(data, ('w12-sv-pokemon', 'w18-custom-probe'))`, then `W16_mount.mount(data)`, then `W17_mount.mount(data)` (after `W17_dex.py` has been rerun since 22:20 UTC).
- `w18-custom-probe` rewrites the 18 stock Fletchling rows (16 zones) round-robin to Restless Sparks, Gnawing Vines, Rushing Currents, Decorator Smeargle, Mosslax and Flygon, every species with one guaranteed-Alpha row. As in TR-W12-2, the first spawn may be save-resident: defeat or catch it and let the spawner repop.
- Pass: each appears with its custom model and animates; names show; the three paradoxes show their typing in battle; Alpha versions appear (bigger, red eyes, Alpha move); battle and catch do not crash; the summary/dex shows the dex text; Save/Continue keeps the catches. Mega: buy Flygonite at the Quasartico Mega Shard exchange (360 shards, first lineup), give it to Flygon, Mega Evolve in battle → Mega Flygon model; Delibitite still works.
- Watch: names longer than 12 characters ("Restless Sparks" 15, "Rushing Currents" 16, "Gnawing Vines" 13) may be cut in some UI or in the saved nickname. If they are, report the screen; fallback names would be Chad's call.
- If a form row is rejected (crash on Decorator Smeargle or Mosslax), report it. Mega Delibird's form row was accepted live, so a rejection is unexpected.

## Not done / next
- Spawn rates in real tables: Decorator Smeargle ~2% of Smeargle spawns, Mosslax ~0.5% of Snorlax spawns (in `W18-CUSTOM-POKEMON.json`), for whoever builds the Paldea spawn tables (ChatGPT Tasks C/D). Paradoxes: Area Zero style placement is up to the spawn-table work; ordinary rows use 1% / +9 Alpha like the rest.
- Translations of names, dex text and Flygonite text (English in all languages for now).
- Flygonite icon is a renamed Delibitite icon (stand-in).
- The SV side of the united game (these species in Violet's own tables) is not built.

## 2026-11-29 22:41 UTC: paused at Chad's request (he is taking the project over in another tool)
- The full rebuild I started at 22:24 UTC (`.pc-work/W12_rebuild_all.ps1`, log `private/w12/rebuild-03.log`) was left running so it can finish cleanly. It was still in its first step (porting species; it had reached species #436 Bronzor) at the pause. Stopping it midway would leave `w12-sv-pokemon` half rebuilt. If the log has no `end` line, the mod is not usable: rerun the script once nothing else touches `private/w12/mods`.
- The typing change (Gnawing Vines Grass/Dragon, Rushing Currents Water/Electric, new move pools and Alpha moves) is already in `W18-CUSTOM-POKEMON.json`, and the running rebuild's W18 step reads that file.
- After the rebuild ends, these steps remain (not done): check `private/w18-paradox-fakemon/custom-report-01.json` (all six `ok`, `dropped_moves`, `alpha_move`); rerun `W17_dex.py` (Tera Python) for the Pokédex text; then run TR-W18-1 above. The rebuild seals the mods itself.

## 2026-11-29 23:00 UTC: reopened in T3 Code (child of Claude-lead); rebuild still running
- `rebuild-03.log` had no `end` line at 22:51–23:00 UTC: the `W12_rebuild_all.ps1` process (PID 43836, `W12_port.py` PID 35300) is alive and still in step 1, at species #729 Brionne. Left running, not touched. Remaining steps after it: W12 remap/icons/alpha audit, W18 custom/mega/icons, W16, spawn probes, seal, `end`.
- Not done yet (all wait for `end`): check `private/w18-paradox-fakemon/custom-report-01.json` (the copy there is from 22:11 UTC, before the typing change, so it is stale until the W18 step reruns); note in CLAUDE-W17-HANDOFF.md, then rerun `W17_dex.py` (Tera Python, from `.pc-work`, PYTHONIOENCODING=utf-8).
- TR-W18-1 staged for the lead (label `paldea-unified-za-w18-custom-lead-01`):
  - `.pc-work/unified-za-w18-custom-lead-01-spec.json` + `.pc-work/unified-za-w18-custom-lead-01.json` (same input and capture frames as `w12-spawn-lead-02`, so the Fletchling area approach and repop are reused; control key `w18_custom_ingredient`).
  - `.pc-work/run_w18_custom_lead_qa.py`: mounts Mega Delibird's `pm0225_51_00` folder and item_2685 icon only (hard links, as `w18-mega-delibird-assets`), then `w12-sv-pokemon` (hard links, private personal copy, via `za_w12_for_w17`), then `w18-custom-probe` (`W12_mount`, every file hash-checked), then `W16_mount`, then `W17_mount`. **Fails closed** until `MANIFEST_SHA` in it is filled with the `manifest_sha256` values for `w12-sv-pokemon` and `w18-custom-probe` printed by the seal after the `end` line. `python run_w18_custom_lead_qa.py --check` verifies them.
  - The Mega Flygon part (buy Flygonite at the Quasartico Mega Shard exchange, Mega Evolve) needs its own input script; not staged.
- 23:32 UTC: that rebuild finished cleanly (`end 2026-11-29T18:32:11-05:00` in rebuild-03.log): 463/463 ported, all six W18 entries `ok`, icons ok, mods sealed (manifest hashes printed at the end of the log). Alpha moves: Restless Sparks Wild Charge, Gnawing Vines Outrage, Rushing Currents Thunderbolt. Dropped as non-Z-A moves: Restless Sparks Jaw Lock/Sucker Punch/Supercell Slam/Throat Chop; Gnawing Vines Dragon Rage/Dragon Tail/Jaw Lock; Rushing Currents Aqua Tail/Rapid Spin/Shell Smash/Shock Wave/Withdraw; Mosslax Belly Drum/Defense Curl/Grassy Terrain/Ingrain/Mega Drain/Petal Blizzard/Rest/Snore/Strength Sap/Yawn. Still to do (paused): rerun `W17_dex.py`, then TR-W18-1.

## 2026-11-30 00:30 UTC lead: rebuild ended, TR-W18-1 queued
- custom-report-01.json (written 23:26Z by the rebuild): all six `ok`. Dropped moves: Restless Sparks 4 (Jaw Lock, Sucker Punch, Supercell Slam, Throat Chop; alpha Wild Charge), Gnawing Vines 3 (alpha Outrage), Rushing Currents 5 (alpha Thunderbolt), Mosslax 10 (incl. Belly Drum, Rest, Strength Sap), Smeargle/Mega Flygon 0. MANIFEST_SHA filled in `run_w18_custom_lead_qa.py` (`--check` both true). W17 dex text rerun after the rebuild.


- TR-W18-2 staged for the lead. Use `.pc-work/AS_w18_mega_spec.json` and the capture gates in `.pc-work/AS_w18_mega.md`. The authenticated Lumiose fixture has 1,032 shards and an unheld QA Flygon in slot 2. Begin with the shop scout through f3450. Static preflight passed. Purchase, equip and Mega still need live calibration in the lead slot.
