# Pokémon Legends Paldea — engineering handoff

**Start on branch `pokemon-za`.** The goal is one offline game in the Legends Z-A engine. A new trainer starts at home in Paldea, plays the Scarlet or Violet opening, earns the Treasure Hunt travel unlock, and takes the first trip to Lumiose. That trip plays the original Z-A opening once. A normal Save, process exit and fresh Continue must preserve the trainer, appearance, party, inventory, location and both campaigns’ progress. The first integration milestone is a playable route from the bedroom through the front door into Cabo Poco on the shared build. [Full product scope](PROJECT-SCOPE.md) · [Campaign coverage by story beat](.pc-work/EJ_story_coverage.md)

This handoff was verified on Windows against GitHub commit `7b103a32809380f92ab4c7bdb6cf86974d3f772f` on 7 December 2026. The fork has two source roots. The repository root contains the Z-A host and crossover launcher. This `paldea/` directory is the published portion of the separate development workspace where Claude and ChatGPT authored the port. Paths beginning with `.pc-work/` in project notes resolve under `paldea/`. A clone is sufficient for launcher development, synthetic tests and install-graph work. Producing the integrated game also requires unpublished generators, player-owned inputs and a qualified host.

## Get to a reproducible baseline

Run these commands in PowerShell from a directory where you want a new checkout. If you already have the branch, start from its repository root at the Python version check. Use a local Python 3.12 interpreter. The verified interpreter was 3.12.14. These checks use the standard library and synthetic data.

```powershell
git clone --branch pokemon-za --single-branch https://github.com/TheMagnumChad/PokeZ-ARecomp-Paldea-Crossover.git
Set-Location PokeZ-ARecomp-Paldea-Crossover
$env:GIT_NO_LAZY_FETCH = '1'
git -c protocol.allow=never rev-parse HEAD
python --version

Push-Location tools
python -B -m unittest test_crossover
Pop-Location

Push-Location paldea/.pc-work
python -B -c "import W21_install as w, W21_layers as layers; steps=w.load_steps()[1]; order=w.topo_order(steps); layers.check(steps); print(len(order), 'install steps')"
Pop-Location
```

Expected at the baseline commit: **16 tests pass** and the second command prints **110 install steps**. The tests exercise both-folder validation, edition selection, build ordering, failed-build recovery and launcher routing with a mocked process runner. The graph check detects duplicate or missing step IDs, cycles and invalid layer-overlap rules. Neither command starts a game.

## Where a change belongs

| Follow this path | What it decides |
|---|---|
| [Launcher commands](../tools/crossover.py) → [game-folder validation](../tools/crossover_game_paths.py) | `main` handles `validate`, `install`, `build`, `play` and `production-play`. `validate_pair` checks Z-A 2.0.2 plus Mega Dimension and the selected SV 4.0.0 edition plus DLC. `za_action` selects the executable and game library. Ordinary Play and sealed production Play have different entry conditions. |
| [Install graph](.pc-work/W21_steps.json) → [installer](.pc-work/W21_install.py) → [layer rules](.pc-work/W21_layers.py) | Search the manifest by step ID. Each entry names dependencies, selection rules, generator command and expected outputs. Start at `load_steps`, `topo_order` and `active` to trace why a stage runs. Stock and Compass, and Scarlet and Violet, can select different stages. |
| [Runtime handoff](.pc-work/W21_runtime.py) → [inventory and seal](.pc-work/W21_inventory.py) → [stack composer](../tools/BH_stack.py) | Follow an enabled stage into the final mount, selected host, launch environment and receipt. `verify_production` in the launcher checks the configured source folders and Compass profile, then verifies the install against its seal before Play. |
| [Publication inventory](PUBLICATION-INVENTORY.tsv) | Look up a missing path relative to `paldea/`. `local only` means the full source stayed on the project PC. `excerpt` means the published document is partial. The inventory records filenames and sizes. It cannot reconstruct the contents. |

## First assignment for an AI with only GitHub

**Make installer readiness diagnosable from a clean clone.** Start in `W21_install.py`. Today `python -B paldea/.pc-work/W21_install.py --check` fails at `from FP_w12 import REVISION`. The inventory confirms that `FP_w12.py` is local only. Copying that one file would still leave many stages unresolved. Run this from `paldea/.pc-work` to reproduce the direct-source count before editing:

```powershell
python -B -c "from pathlib import Path; import W21_install as w; s=w.load_steps()[1]; missing={i:[f for f in w.source_files(v) if not Path(f).is_file()] for i,v in s.items()}; print(sum(bool(v) for v in missing.values()), 'affected steps,', len({f for v in missing.values() for f in v}), 'distinct missing paths'); print(missing['w4-dlc-sources'])"
```

The published manifest gives **86 affected steps and 108 distinct missing paths** across all profiles. The example step names `AM_dlc_places.py` and `AQ_dlc_streaming.py`. This counts direct sources declared through `source_files`. Python imports and private runtime inputs can introduce additional dependencies.

Deliver an explicit source-only check that uses the existing graph and layer validators, lists missing sources by step, and marks entries recorded in the publication inventory. It should work from an arbitrary clone path with no game folders, D: staging or private config. Acceptance: reproduce the counts above on this revision, reject a synthetic cycle or unknown dependency, and keep the 16 launcher tests passing. Preserve the full install check and production seal requirements. A successful graph check establishes the graph’s consistency; missing inputs must remain visible to the caller.

**A second independently reproducible task is the optional private launcher route.** Run `python -B tools/A_test_paldea_private_route.py` from the repository root. Its direct entry point tries an in-memory patch and reports “The launcher patch no longer matches the checkout.” Under unittest the fixture calls an older three-argument `za_action`; the current function also requires validated `za` and `sv`. Read [the route helper](../tools/A_paldea_private_route.py), [its four synthetic tests](../tools/A_test_paldea_private_route.py) and the current `za_action` together. Reconcile the optional route with source validation and unified-stack selection. Test stock selection, sealed opt-in, conflicting flags and a tampered artifact. The older [launcher diff](../A_launcher.diff) records the original intent.

## Gameplay state worth carrying forward

| Area | Evidence the next engineer can use | Next player-visible proof |
|---|---|---|
| Paldea opening | Private house runs `nr-ek5-bed` and `nt-ek5-mom` reached the interior. The house audit identifies the interior spawner path and missing motion dependency behind the old hang. Mom later appeared with her model, label and speech. [House audit](.pc-work/XJ_house_status.md) | Mount the OY Cabo Poco door registry on the shared build, walk outside into `p1_wrlv`, find Nemona and regain control. The published checkout omits `EK5_stage.py`. The old door spec predates shared-build composition. |
| Academy ↔ Lumiose | Earlier host runs reached Gare, restored Lumiose text and saved. A repeat seed selected `keep-za-progress`. The first-opening case requested an opening room. [Travel audit and run labels](.pc-work/SX_travel_status.md) | Start from the real Treasure Hunt gate. Observe the playable Z-A opening, save, exit, Continue, repeat the trip and verify the opening stays consumed. Check party order, wallet and return to Academy. |
| Synchro battles | The published launcher selects release 57. Its imported-attack check consumes historical cases `912h`, `912w` and `906q` on `57strike`, and `906l` on `57far`. All require damage above one between frames 3670 and 3810. The two dash cases check horizontal displacement; the ranged case checks trainer separation at frame 3670. [Qualification code](.pc-work/Synchro_teaser_play.py) | Pin the new host, library, seed and input. Prove a target hit from the controlled Pokémon, a miss or target-loss control, and recovery to trainer control. Raw receipts and required imports `Synchro_preview.py` and `build_za_hotel_host_clock.py` stayed local. |
| Remaining campaign | The story matrix maps opening, gyms, Titans, Star, Area Zero and DLC to owners and evidence. One SV flag survived a Save/Continue probe. The roadmap covers world streaming, capture, Dex, mounts, clothing, items and moves. [Story matrix](.pc-work/EJ_story_coverage.md) · [Workstream roadmap](ROADMAP.md) | For each beat, play the trigger, observe the battle or interaction, verify the reward once, then Save and Continue. Record the edition, profile and host. A staged row or read-only catch calculation only establishes that stage or calculation. |

## Resuming on the project PC

The launcher checkout is `D:/Games/Paldea/PokeZ-ARecomp-Paldea-Crossover`. The full authored workspace is the separate `Pokemon Legends Paldea` directory under the owner’s OneDrive Documents/ChatGPT folder. Private hosts, signed seed copies and run receipts live under `D:/Games/Paldea/pc-agent-20261114/private`. At handoff, `D:/Games/Paldea/shared-build/current.json` selected `za-mh-75`, `cand-current.json` selected `za-mh-69`, and the Synchro launcher selected its own release 57. Read the live selectors before choosing a host.

Claude leads the project. The last checked `LOCK TURN` granted ChatGPT the Synchro battle window through **2026-12-09 05:00 UTC**, subject to an earlier handback. In the full authored workspace, run `rg -n '^LOCK TURN:|^## Claims' CHATGPT-TASKS.md`, then search the specific task. The live claims, Lumiose hold/release messages and ordinary lock govern native execution. GitHub contains a historical snapshot and grants no test window. [Project rules](AGENTS.md)

For an authorized native run, use the slot owner’s current wrapper with one fresh label, a disposable private save copy, a hidden muted host and internal scripted input. Read `private/runs/<job-label>/profile.json`, the lane’s replay receipt and the frames for the acceptance condition. Record host/library identities, edition, profile, seed label, input and result, including lease release and child exit. Keep originals, keys, saves, game code, generated libraries and raw evidence private. Commit authored changes locally, use the owner’s milestone-push process and keep Actions and cloud builds off.
