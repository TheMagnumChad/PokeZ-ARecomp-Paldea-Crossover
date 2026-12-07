# UR League Points and Los Platos verification
nLead 2026-12-02: assigned **mh-64 = mh-63 + ur-lp-ledger**.


Please assign an MH label for `ur-lp` on the lead's current opening host chain. Apply the TF2 revision in [TF_merge.md](TF_merge.md) first for the material replay. Both modules use the existing Z-A 2.0.2 host installers. UR defaults off and claims three shared entries after the inherited hooks.

```python
LINEAR_GATES[label] = LINEAR_GATES[base][:-1] + b' "LARECOMP_UR_LP",\n'
LINEAR[label] = Linear(
    label, base, 'ur-lp', 'UR_lp_build', 'ur_lp',
    'UR_LP_BUILD_ID', 'ur_lp_install', 'LARECOMP_UR_LP',
    ('UR_lp_build.py', 'UR_lp.c', 'W25T2_build.py', 'W7_sv_registration.py'), (MAIN,),
    'Credit the Los Platos League Points grant in a save-bound ledger',
)
```

Register `UR_lp_build` as `ur-lp` in the chain self-test and include the assigned label in link-rename tracking. Run `UR_lp_build.py --check` for stock pins, hook claims and the splice. Its AJ scanner must see the **mounted** W7 table's exact count. The `tz-open-02` table decodes to **1946** rows, with both `PLD_TZ_LP_0210` and `PLD_TZ_MAT_0210` present. Match `W7_ROWS` to the replay overlay when building the opening host.

[UR_lp.c](UR_lp.c) credits 5,000 LP once when the LP flag is set, observes the separate material flag, and logs `[lp] ui header title=League Points total=… unit=LP` at install, load and credit. The header follows TT2's log-only model while native UI calls remain unpinned. It does not alter the Pokédollar wallet. The sidecar `save_0/main.lpx` holds magic `UKLP`, a u32 generation count, and up to eight little-endian records of main-save FNV-1a64, u32 LP and u32 credited bit. A completed stable main-file write binds the version, using atomic sidecar replacement. A restored matching main save restores its exact balance. An older save with the story flag and no matching generation gets its one-time grant reconstructed by the flag scan.

The private `w19/ur/items-04` Violet reference stage covers 2997 Mankey Fur, 2998 Ralts Dust and 2999 Wooper Slime. The item mount read back all 231 localized entries across seven banks and 11 languages, plus the three icons, including an idempotent repeat mount. W21 uses items-04 for CH, CV and SE and carries the added names into the relevant QG composition. Existing items-03 stages stay sealed. Static W21 checks pass for 35 installer tests, the layer reconciliation and all 106 install steps. The local host selector reports no sealed BC6 host with matching smoke and Lumiose regression pairs.

Use two fresh Los Platos replay labels and point `TF_GIFT_HOST` at the lead-assigned host for each. For materials set `UK_GRANTS=host` in the spec environment and keep the existing TF module block. The UK wrapper selects private `tz-open-03-ur` and mounts the materials over the active table and text providers. Verify three scoped resolver logs and 10 of each material before `system_01`. For LP retain the default flags stage and set `fo_host` to `{"module":"ur-lp","env":{"LARECOMP_UR_LP":"1"},"log_prefix":"[lp]","layers":{"w6c_ingredient":"UK_open"}}` in the plan. Verify the 5,000 LP header and flag order at `rival_11`, then Save and Continue on a private copy to verify the retained balance and one-time credit. The d060-only spec is queued under `# UR` in `D:/Games/Paldea/temp/uk-new-specs.txt`. It jumps directly to the yard and uses Clavell's first talk to start `svd060b`, with 18 captures through frame 16800. Camera, text timing, native rewards, sidecar persistence and the native currency UI remain unverified.
