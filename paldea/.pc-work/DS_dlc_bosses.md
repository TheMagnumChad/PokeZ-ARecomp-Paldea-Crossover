# DS DLC story bosses

Claimed DS for static work. Claude owns native tests. W9 already stages seven Kitakami phases and validates Rogue cfgs. DS will check source identities, field dispatch, capture and the additional DLC encounters against the private inputs.

The SV event scenes identify the Loyal Three in sdc01_0400, Ogerpon in sdc01_0460 and Bloodmoon Ursaluna in s1_side02_0050. The 25 Snacksworth release events belong to the mainland field. The paradox pre-start scenes change Pokémon between edition variants. Terapagos's arena belongs to the Underdepths room a_w23_d11. Its coordinates use the room's local frame.

Both player-copy source audits joined 33 encounters to species-matched actors, one area-parent link and one scenario-child link each. The parser preserves explicit and level-up move selection separately. The private catalogue records source moves that the moves-03b real-time table cannot execute. The first Terapagos phase uses its Normal learnset at the first event row's level. Its Terarium interaction uses Blueberry's actual biodome entrance as an authored access point to the W9 arena.

Both revisions passed arena table and move readback for 45 phases and 38 model cfgs. The first Okidogi spec lint found the expected missing Kitakami stack. Cross-checking the W4Z handoff identified the current Area Zero field ID, p1_az0b. The final revision uses that ID and adds a fixed field symbol gated by terminal victory for post-battle capture.

## Staged revisions

| Profile | Encounters | Arena phases | Fixed capture rows | Files |
|---|---:|---:|---:|---:|
| [Stock](D:/Games/Paldea/pc-agent-20261114/private/w9/staging/w9-ds03/overlay/overlay-manifest.json) | 33 | 45 | 34 | 526 |
| [Compass](D:/Games/Paldea/pc-agent-20261114/private/w9/staging/w9-dsc03/overlay/overlay-manifest.json) | 33 | 45 | 34 | 526 |
| [Okidogi probe](D:/Games/Paldea/pc-agent-20261114/private/w9/staging/w9-ds-oki03/overlay/overlay-manifest.json) | 1 | 2 | 1 | 438 |

Each full revision includes five Kitakami encounters, Terapagos, the two paradox encounters for the selected edition and all 25 Snacksworth releases. The retained local Violet 4.0 image supplied the checked fixtures because the launcher has blank game-folder settings. The builder opens the selected image for each source member. Compass overrides come from the validated applied layer. Moves-03b must match the edition, source move-table digest and configured-copy or reference mode. A configured build with multiple matching releases can select one with `DS_MOVES03B`.

Forty of the 45 arena phases change level or executable moves between profiles. Fourteen stock loadouts and seven Compass loadouts include at least one move held by moves-03b. Their full SV move IDs are retained in the private manifests. The native rows use the executable subset. SV's default-move selector takes the latest four eligible level-up moves. The Rogue presentation and damage scaling use W9's conventions.

## Field dispatch and capture

The W6 Fix 4 map and speech records dispatch command 39 to the first phase. A registered campaign flag selects the normal or strong Kitakami sequence. The native boss table chains Ogerpon's four masks in SV order and Terapagos's three forms. The mask intros use W22's locked mask types and the final Terapagos intro uses Stellar. W22/W9T live passive effects and the action of the native phase chain await gameplay qualification.

All fight phases carry the Z-A capture prohibition. Only the terminal result sets the encounter win flag. That disables the attendant and admits one W5 fixed wild symbol in the same location. The Loyal Three use their separate SV post-story capture rows. Ogerpon retains the won difficulty in its capture level, Bloodmoon retains its form and Terapagos returns to Normal. Defeating the symbol permits respawn. The source table sets repopulation after capture to zero. Persistence across save and reload needs a native test.

The paradox scenes keep their Area Zero coordinates in the W4Z field `p1_az0b`. Snacksworth uses the mainland W4 field `p1_wrlv` and each source release row's W7 state-work key. DS admits state 1 as the released state. Treat distribution and the live state writer require separate integration. The Underdepths room importer is pending. The Terarium entrance attendant provides an authored route to the Terapagos fight, and the private manifest preserves the actual room and local position for that importer.

## Dependencies and lead replay

The full revisions use W12-03b, W16 v6 and moves-03b. Of the 38 model cfgs, three already exist in Z-A, five come from Z-A plain cfgs and 29 come from sealed W12 plain cfgs. Bloodmoon accounts for the last cfg. DS reproduces W12's host selection and cfg rename, then requires a byte match against the finished W12-03b model before mounting the full revision. The Okidogi probe uses the sealed W12-02 and W16 v3 dependencies.

The fixture reads every listed private member and exercises regular and strong admission, all phase transitions, terminal-only victory writes, released and unreleased Snacksworth states, field-capture gates and both predecessor field-root variants. It also checks the private travel destination, replay frames and input bounds. [Fixture](DS_dlc_fixture.py)

The lead can run the fresh Okidogi spec after the W4D2 Kitakami stack passes verification. It uses Codex Python 3.12, the hidden muted runner, a private copy of `lumiose-open-01`, 18 captures, a frame-16200 stop and a 2400-second timeout. BF lint reports one missing input, the composed Kitakami manifest. The runner calls the W4D2 verifier before starting QA. Review the attendant, boss bar and damage, matching model/cfg reads, victory return and capture separately. [Stack prerequisite](unified-za-w4d2-k1-stack-st01-spec.json) · [Okidogi spec](ds-k1-oki-a01-spec.json)
## Final static checks

Both full overlays passed readback for 33 encounters and 45 phases. Reconstructing the per-model bousou cfgs matched all 38 receipts in each profile and the one Okidogi receipt across both probe phases. Bloodmoon Ursaluna remains gated on the sealed W12-03b plain cfg for `pm1007_11_00` matching the staged digest.

Both scene variants for the boss and capture zone exist for every DS target. In-memory linking passed on both roots of the sealed mainland, Kitakami and Terarium predecessors. Final mount verification still requires the W4 manifests for `p1_wrlv`, `p1_dk1v`, `p1_db2v` and W4Z `p1_az0b`.

The W9 allowlist already contains all three sealed DS names. Each dispatches to the DS mount handler.

Rechecked the unused Okidogi label and Windows paths with Codex Python 3.12. The checked plan requests 18 captures and stops at frame 16200. The timeout is 2400 seconds. BF lint exited 1 with only the missing p1_dk1v manifest.

Recorded the static results and remaining gates in [CHATGPT-REPORT.md](../CHATGPT-REPORT.md).
