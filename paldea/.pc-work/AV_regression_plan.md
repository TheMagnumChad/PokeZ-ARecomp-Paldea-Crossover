# W15 Lumiose regression

Run these in order for each promoted stack. Claude-lead submits each spec separately through the ordinary `claude_lead_slot.py` workflow after the shared slot is released and the drives are quiet. Review the first leg before submitting the second. The harness uses the existing hidden, muted native runner with internal controller input and private saves on D:.

| Order | Ordinary slot spec | Native label | Captures | Stop |
| --- | --- | --- | ---: | ---: |
| 1 | `AV_play_spec.json` | `av-lum-play-01` | 18 | 14,490 |
| 2 | `AV_continue_spec.json` | `av-lum-cont-01` | 14 | 9,280 |

Static preflight from the workspace root with the same Python as the specs:

```powershell
python -B .pc-work/AV_regression.py check .pc-work/AV_regression_cases.json
```

The preflight reads authored controls, signed seed metadata, the build receipt and sealed layer inventories. The native runner verifies the actual supplied main against the pin, inventories the save, and copies it into the first run's fresh private directory. The second leg accepts only the first leg's closed ordinary-slot job on the same pinned stack and copies that leg's exact output main. The first output stays available for later comparison. Use new labels for repeats and update both specs and the second leg's seed reference together.

## Stack in this pair

1. W18's Mega Delibird model directory and item icon from Live_05, using the asset-only helper from `run_w18_custom_lead_qa.py`.
2. `w12-sv-pokemon` using the sealed W12 mount, manifest `90fd765b…6dd`. This contains the W18 custom Pokémon rows, models and Flygonite data. The verified copies keep W17's personal table edit inside each run's data directory.
3. W16 behavior and animation catalogue overlay, manifest `1b16441e…526`.
4. W17 Pokédex data and text overlay, manifest `f4258bc3…237`, with its Lumiose section.
5. The built and released scoped Driver/clerk host `za-clerk-unpause-12` and the taxi overlay from `za_station_clerk_unpause_scope.py`. The helper writes the two stock fallback files to each run's private data directory. Lumiose should continue to serve the stock taxi content.

The W18 encounter-remap fixture replaces the stock Fletchling route's targets. Use `w18-encounter-probe` with its `d3ea2067…3e8` manifest and an appropriate encounter control for a separate diagnostic. The gate below uses the stock encounters.

To test another promotion, copy the cases and specs with fresh names, set the ordered `stack.layers` and its full manifest pins, then run preflight again. `host: null` selects the verified reference host. For a candidate host, point `host` at its private build directory, closed ordinary job, receipt kind and receipt SHA-256. Select `driver-clerk` and/or `w17-views` in `features` only when that host implements them. A W17 view host must match the requested section. Its authored view file is supplied with the QA unlock and setter both off. This queued pair covers W17 data on the scoped Driver/clerk host. A promotion containing native W17 view hooks needs the corresponding build selected and must demonstrate the stock Lumiose view through its normal controls.

## Evidence required to pass

Both jobs must exit cleanly, produce the entire capture series and release the slot. Read the two native `receipt.json` files, the `AV_receipt.json` files and the frames under each private `unified-za-qa/<label>` directory. The play output main hash must equal the Continue input main hash. Both AV receipts must agree on the stack and mount hashes. A technical exit alone is insufficient.

| Leg and frames | Required gameplay evidence |
| --- | --- |
| Play f04430, f04810, f05180 | Original Hotel Z lobby and its NPCs render. The original exit reaches the Hotel Z exterior in Vert District, then directional input moves the avatar down a Lumiose street. Visible NPCs have their expected appearances and the retail frontage renders. |
| Play f05480, f05750, f06680, f06990 | The original menu, full party, Boxes, Pokédex title and usable stock Lumiose grid render. Check familiar stock entries and their icons. Tabs or appended data may reflect the nominated build. |
| Play f07940, f08710, f09190 | The original Lumiose atlas and position pin appear. The stock Travel Spots filters include Cafés and Zones, and Wild Zone 1 is selectable. |
| Play f10860, f11360, f12650, f12730, f12970 | The Wild Zone 1 gate opens normally and the avatar reaches its original street. Record the native target's species, level and any visible markings. A normal lock, throw and successful catch must be visible. The retained replay's shiny result is incidental. |
| Play f13590, f13950, f14460 | Original menu and Save Progress panel, followed by the manual “You saved your progress!” confirmation. The wild catch autosave is useful intermediate evidence. |
| Continue f00850, f02480, f03070, f03640, f04390, f04770, f05700 | A new title process accepts Continue on the Save from play, returns to the expected field and opens the original Boxes UI. Confirm the caught Pokémon in storage against the catch frames. The retained stock replay used Box 20, row 2, column 6. Follow the actual storage slot if the fresh catch lands elsewhere. |
| Continue f06130, f07220, f07520, f08200, f08440, f08660, f09080 | Native map travel to a listed Lumiose café lands at the original street or frontage. Verify the vendor and a readable stock service menu with recognizable goods and prices, then end the run. The route uses no purchase confirmation beyond opening the service menu. |

Use the retained Hotel exit control `unified-za-hotel-exit-clock-leave-01.json`, Pokédex navigation `unified-za-w17-probe-nav-02.json`, Wild Zone/throw sequence `unified-violet-academy-native-wild-throw-02.json`, stock Box navigator `unified-za-stock-wild-catch-box-before-01.json` and manual Save controls `unified-za-stock-hotel-resave-01.json` as timing references. The stock Hotel exit and city-to-zone/catch controls come from different retained sessions. The composed schedule, storefront approach and time-dependent moving target still need calibration on the promoted build. Preserve the observations and mark an unresolved timing, cursor, encounter or vendor cue inconclusive. Use fresh labels for any calibrated replay. A crash, missing original NPC or shop, broken stock UI, failed native Save, or absent persisted catch is a regression.

## W15 mh-21 regression matrix

Run each row left to right through the ordinary lead slot. Both rows use the pinned mh-21 host, W12, W16, W17 Lumiose data, W18 assets and rows, the W20 moves-05 data, and the composed p1_wrlv world with BC5 lighting. The moves learnset changes for species and forms present in W12 are applied before W17 numbering. Moves-06 and newer require a later host.

| Mode | Play | Continue from Play | Trainer battle |
| --- | --- | --- | --- |
| Off | `LD_off_play_spec.json` | `LD_off_continue_spec.json` | `LD_off_battle_spec.json` |
| On | `LD_on_play_spec.json` | `LD_on_continue_spec.json` | `LD_on_battle_spec.json` |

The off arm requires zero module switches in the boot log. The on arm enables the release values mh-21 implements (CV sidecar, meal power, follower animation, and ride). The boot log must show all four values. Shop pricing, picnic, JA ride and W25T3 require later hosts. Review the café vendor and prices in both arms as a stock UI check.

Use the AV gameplay evidence above. Check f03890 for a visible response to the Hotel Z interaction input at f03660. If that frame misses the response, calibrate a private replay before passing the interaction. The trainer leg independently replays a16c on the full stack with its private quest-state trigger and travel shim. At f10200 and adjacent captures, require the Distan/Binacle send-out and the original battle HUD. Review later frames for normal battle input handling. AV has no stock Mega Evolution route. Native gameplay and timing in this matrix await the lead's run.

Static preflight uses `python -B .pc-work/LD_regression.py check .pc-work/LD_off_cases.json` and the same command with `LD_on_cases.json`. Each ordinary spec also passes `BF_spec_lint.py`.
