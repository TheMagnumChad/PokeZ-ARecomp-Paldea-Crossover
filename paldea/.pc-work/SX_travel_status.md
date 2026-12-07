# SX: Lumiose <-> Academy travel loop status (static, 2026-12-02)

Sources: ROADMAP W1, PROJECT-SCOPE.md section 3 (design), W1_first_trip.md, CLAUDE-CHECKPOINT.md lines 706-722, MH_rerun_order.md, run logs under private/runs. QA frame folders for these labels were not found on D: (private/qa has no cl-drv-d9/cl-w1-f2/cl-drv-tw), so "verified" below means runner passed + log lines; frame review was not re-done.

| W1 sub-item | State | Evidence |
|---|---|---|
| Academy -> Gare ride with Yes/No-only menu, no destination submenu | verified natively (earlier hosts) | t13 (Yes+Save at Gare, clerk-unpause-05); t28/t29 on -16: prompt, ride, Station Front, Lumiose restore, Save |
| Ride chatter trimmed (rows 70-90/96-106/112-122) | verified natively | t14: one empty box then arrival, ~600 frames vs ~1000. Residual "one empty box" during ride not removed |
| Whereabouts sub-menu skipped | verified natively | clerk-unpause-05 (t11/t13) |
| Scope edit to the Academy Driver only (Lumiose stock restored) | verified natively | t28/t29 "Lumiose restore (area timer)" f7075/7076, 5 categories restored; stock-Driver isolation (W14) not separately verified |
| Fresh-Continue talk (prompt + Yes/No) | verified natively on -15 (d7); -16 d8 bubble blank; d9 (live TextResource root) runner passed, log shows `read text ... holds edited at 969` | frames for d9 not located; overhead bubble "Need a ride?" after Continue UNVERIFIED |
| First-trip decision (keep-za-progress on seed) | verified natively | t29 (`cl-drv-tw`): `decide 7426 ... keep-za-progress`, no opening-room |
| First-trip opening room request (fresh override) | partially verified | f2 (`cl-w1-f2`): `decide ... opening -`, `opening-room 7419 1`; platform frames not confirmed, NULL point only |
| Opening point on t1_ev001 | resolved statically | W1 uses the stock area-default start. The opening script's subsequent position is a separate post-demo move. SY opening case requires one successful room request and scene read, with platform frames for review. |
| "Opening plays exactly once; second trip does not replay" | SY revision staged | W1 reads the durable W7 gate before deciding and writes it through the native setter in the opening tick. Repeat must read it after fresh Continue even with the override. |
| Fare handling | waived by design, native check pending | The Academy taxi jumps skip fare dialogue and debit. SX fare spec now asserts equal authenticated seed and Gare wallet values. |
| Return trip Lumiose -> Academy (Station Driver/train, "Adieu") | fresh spec, native check pending | SY return resolves the current W21 selection (mh-25 at authoring) and requires one Adieu request and an authenticated same-party Academy Save. Older hosts verified Adieu. |
| Gare arrival flags (DEX_LUMIOSE, ZA_OPENING_STARTED; TREASURE_HUNT_OPEN at Academy) | staged-only | The SY decision writes the two Gare flags. The shared W7S arrival module still handles the Academy flag. |

## Remaining native checks

1. Assign and build the SY revision using [SY merge](SY_merge.md). Review the stock opening entry frames and whether the intro reaches the playable platform. The QA override exercises the decision without changing existing native story flags.
2. Verify the persisted gate with the repeat spec. Its opening submission and saved round trip are separate controls. The natural opening-platform-to-Gare route still needs a continuous replay.
3. Verify Adieu on the W21-selected host and check the fare frames for the absent prompt. Review d9 frames for the overhead bubble after fresh Continue.

## New fresh-label specs (all lint OK with BF_spec_lint.py --deep; run labels absent from private/runs)
Wrapper: `.pc-work/SX_trip.py` (reuses W1_t29/W1_d9 machinery; no host changes). Listed in D:/Games/Paldea/temp/sx-new-specs.txt.
- `SX_sx-ftrip-f3-spec.json` is retained as the earlier named-point probe. The SY opening case selects the stock default point.
- `SX_sx-fare-01-spec.json` (`...-sx-fare-01`, QA `sy-fare`): t29 route on the W21 host with Save at Gare. Review f5820–6600 for no fare prompt. The runner requires a changed, authenticated Gare save and zero wallet delta from its authenticated seed.
- `SX_sx-talk-d9-spec.json` (`...-sx-talk-d9`, QA `cl-sx-d9`): fresh Continue Driver talk. Needs first `SX_trip.py talk plan` (writes plan unified-za-cl-drv-d9-style file for `cl-sx-d9`; not run here). Pass: bubble "Need a ride?" at f2380-2460, prompt at ~f2780, Yes/No only.
- [SY return](SY_sy-return-a01-spec.json), QA `sy-back`. Choose Adieu on the current W21 host. Require one native Academy request, then a new authenticated Academy Save with the same party and wallet. Review f4160 for the choice, f5050–6880 for arrival, and f8380 for Save.
- [SY repeat](SY_sy-repeat-a01-spec.json), QA `sy-open`, `sy-first`, `sy-repeat`. First check one stock-point room request and scene read. Then save the W7 gate and unchanged wallet at Gare on the progressed route, resume that save in a fresh process, take the AK native Academy door fixture, and ride the Driver under the fresh override. Require `keep-opening-started` and zero room requests or W7 opening writes on that second trip. Both new specs passed deep lint and their run labels were absent at authoring. Listed in `D:/Games/Paldea/temp/sy-new-specs.txt`.
