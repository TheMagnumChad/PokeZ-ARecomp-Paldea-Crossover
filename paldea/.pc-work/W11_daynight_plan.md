# W11: SV-style continuous day/night and weather in Paldea, Kitakami and Blueberry (Claude-2 plan)

Status 2026-11-29: plan only, no build. User requirement: no Z-A day/night cutscenes outside Lumiose; lighting blends continuously like SV; SV time-of-day and weather-dependent spawns.

## What is already known (from PC-CURRENT.json and ChatGPT T)

- The clock keeps running in imported areas when the area row has `isTimerSuspend` false. W4 outdoor rows clone Lumiose's `t1` row, which has `isTimerSuspend` false, so imported Paldea areas already run the clock (`za_academy_native_day_night_clock_keeps_running`: the Academy room had to be switched from 1 to 0).
- The Z-A phase change is a scripted presentation: the dawn event is a named event equality in `main.blua` child 242 (words 16648-16649); its dispatcher calls the event constructor in `event_ik` child 6350 (`za_academy_dawn_presentation_source_boundary`). The ee801/ee802 presentation scene (camera + light applier) is requested after the event is active (`za_dawn_live_named_event_precedes_exact_camera_read`, `za_academy_dawn_native_submission_and_cleanup`). A first bypass attempt was rejected (`za_academy_dawn_enqueue_and_rejected_bypass`).
- Native clock and weather can be read under one held world reference (`za_native_live_same_reference_clock_and_weather`, Lumiose Online `world.cpp` mapping).
- Violet declares morning/noon/evening/night eligibility for all 955 wild species rows (135 restrict a phase); weather filters still to find (`violet_original_four_encounter_phase_predicates`).
- Each Violet terrain tile has its own light file `field_graphic/terrain_env/env/ter_XX_YY.trlgt`, plus `env/offset/weather_*` offsets (ChatGPT T).

## Plan

1. **No cutscene outside Lumiose.** Patch the decoded dawn/dusk event dispatch the same way the Driver taxi script is patched (`za_station_clerk_unpause_taxi.py` verifies and replaces words in the decoded `event_ik`/`main.blua` on load): make the phase-change event branch skip its presentation when the current area id starts with `p1_` (W4 areas) or the DLC prefixes. Because scripts load once at boot (the Driver scoping lesson), the check must be a runtime condition (a host-side flag read by a small hook at the event constructor `event_ik` child 6350 / its native enqueue), not a boot-time file swap. The phase itself (clock value, encounter tables) must still advance; only the presentation is skipped.
2. **Continuous lighting.** Per frame, read the native clock (existing resolver) and blend the area's light between the four phase presets. First version: drive the stock Lumiose sky/light applier already in the area (W4_sky) with the clock; second version: port Violet's per-tile `ter_XX_YY.trlgt` and weather offsets into the area scene as the light source.
3. **Time and weather spawns.** Feed the same clock phase and weather into the W5 spawn selection: translate Violet's TimeTable flags (morning/noon/evening/night) into the Z-A encounter rows' phase conditions (Z-A WildZone rows already carry `phase_condition`), and add weather conditions once Violet's weather filter field is located.

## First static steps (no test window needed)

- Decode `main.blua` child 242 around words 16648-16649 and `event_ik` 6350 to find the smallest condition to gate (reuse the Lua word tools used for the taxi patch).
- Map Violet TimeTable flags to Z-A `phase_condition` values from the stock WildZone rows.
- Locate Violet's weather filter in the encounter/point tables (ChatGPT T has the weather offsets).

- AF static hooks, private light staging and lead replay recipe are indexed in `AF_daynight.md`.

