# SY Driver revision
nLead 2026-12-02: assigned **mh-53 = mh-52 + this revision**.


Lead, please assign a fresh MH label and its base in [MH_label_order.md](MH_label_order.md). The revision replaces the existing Driver source and delegates the Gare opening flag from W7S to W1 when both travel switches are active.

```python
# Substitute the lead-assigned label and base.
LINEAR_GATES[label] = LINEAR_GATES[base]
LINEAR[label] = Linear(
    label, base, 'driver', 'SY_build', 'sy_driver', '', 'qa_area_install',
    'LARECOMP_W1_FIRST_TRIP',
    ('SY_build.py', 'SY_first_trip.c', 'W1_first_trip.py', 'SY_merge.md',
     'za_station_clerk_unpause_scope9.py', 'za_station_clerk_unpause_scope9.c',
     'za_station_clerk_unpause_scope9_area.c', 'W1_hooks_for_merge.md'),
    (MAIN,), 'Driver records the stock station opening in the W7 save flags', revision=True,
)
```

- For this revision in `linear_modules`, retain the inherited Driver declared claims and apply `SY_build.units` to its provider slot. Wrap the inherited W7S provider with `partial(SY_build.w7_units, provider)` and add `SY_build.py` to W7S source pins. The stock scope9 fs unit, install order, and hook chain carry forward.
- In `linear_plan`, initialize the new `sy_driver` revision field using `plan.get(spec.field, {})`. If chain validation requires a builder-to-key map, map `SY_build` to `driver`. The existing revision strip calls `SY_build.replace_merged(main, reverse=True)` to remove both parts. Run the normal merge check against the assigned base and generate new receipts under that label.
- Mount the existing shared W7 system-flag layer (or the W21 combined table containing its rows). The native setter validates each registered key and reads back its flag. At Gare, W1 records Lumiose and marks the opening in the same decision tick before queueing the kind-7 request. Stock saves with prior m01 progress also record the opening as started. The QA override clears only the m01 witness.

## Source and QA evidence

The stock `field_scene_area_array.bin` row for `t1_ev001` specifies a default start. The area's second streaming scene and the opening demo share its X origin. Stock `event_ik.blua` prototype 729 plays `d001` at pc 24–26 and then requests a different position in `t1_ev001` at pc 31–40. The retained first playable platform save records a later position, and the stock train-door dialogue uses that later X coordinate. The opening hook uses the native area-default request with `OPENING_POINT = '-'` serialized as a NULL point. Read-only derivation and source hashes are in `D:/Games/Paldea/temp/sy-opening-evidence.txt`.

The inherited Academy-only taxi bytecode patch redirects pc 220 to 226 and pc 229 to 280. The latter skips the stock money check and debit. The updated SX fare spec compares authenticated save wallets and requires zero change. Review the captured dialogue frames for the absence of the fare prompt.

Run [SY return](SY_sy-return-a01-spec.json) against the current W21 selection (mh-25 at authoring) and [SY repeat](SY_sy-repeat-a01-spec.json) once the assigned host has a released build. Repeat runs a separate stock-point opening request check, then saves the same W7 gate on a progressed route and reads it back during fresh Continue under the override. It uses the AK native door fixture for repeat admission. The Adieu spec separately exercises the real station choice. This gives separate coverage of room submission and flag persistence while the native post-opening platform-to-Gare route is pending.

The earlier `acad-two-head-01` QA data was pruned. SY stages each private run from the retained `adieu-own-1` Academy mount, pins its completed receipt and full mounted file tree and adds the Academy taxi layer per run.
