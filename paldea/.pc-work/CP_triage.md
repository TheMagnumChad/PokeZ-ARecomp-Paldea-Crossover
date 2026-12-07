# CP overnight run triage

Static handoff for the lead. The original runner logs confirm that AK failed during mount, W7S at the talker-bank gate, AS at the launcher parser pin, the always-on map at compile, and BB at stage verification. W1 and both always-on map routes stopped at their predecessor checks. AV Continue stopped because Play had not passed and released.

1. AK and W1. The existing static edits use short AK mount labels `ak-sa-03` and `ak-re-03` and W1 label `w1-ft-03`. The longest observed original AK path was 252 characters. The new AK labels remove at least ten characters, leaving at most 242 under the 247-character ceiling. AK retains its completed -02 build. Run the linted AK -03 run, W1 -03 build and W1 -03 run specs in that order. W1 checks the release of AK's current run label.

2. W7S. The exact stock placement and NPC talk table identify the row in `t1_A01.dat`. P2 captures show the actor with a blank overhead bubble at frame 2440 and no conversation at frame 2690. The d7 Driver control shows an interaction prompt at 2440 and a conversation at 2690. The fresh P3 diagnostic checks for the exact bank read. R3 consumes only the exact row after P3 passes and releases, and requires one in-window flag write. Run R3 only if P3 also shows a conversation. A repeat of P2 means the actor's interaction binding is still unresolved.

3. AS Flygon. The existing AS entry-point edit applies AJ's exact party-parser section contract while seed mounting and transaction validation run. The current launcher passes that contract. The fresh -02 wrapper and control labels use the original candidate frame timings.

4. Always-on map. The existing lead adapter applies MH's exact forward declaration and watch-variable hoist to the standalone source and updates its receipt hash. Both edits were checked on the composed bytes. Run the new -02 build, Lumiose route and Paldea route in that order. Both routes stop at frame 4700 with nine captures.

5. AV. The outer Play job timed out at 1050 seconds before its receipt was written. The native log reaches about frame 12507 at 240 seconds of gameplay. Both -02 wrappers allow 2400 seconds for the layer preparation and native leg together. Continue points to the new Play label. The linter accepts that paired future seed with a warning. The harness still requires the signed Play output and release. Route bounds passed static validation.

6. BB. The existing requalification accepts the current W4 manifest against the sealed BB inventory. All ten sealed entries passed verification. The standalone host source includes both declaration-order repairs and records the updated digest. The three -02 replay plans fit the capture and stop bounds. Run build, list, full list and places in that order.

## Run order

1. `AK_unified-za-w7-arrival-03-run-spec.json`
2. `W1_unified-za-w1-first-trip-03-build-spec.json`
3. `W1_unified-za-w1-first-trip-03-run-spec.json`
4. `W7S_p3-talker-probe-spec.json`
5. `W7S_r3-beat-run-spec.json` after a successful P3 with visible talk
6. `AS_w18_mega_02_spec.json`
7. `unified-za-map-always-on-lead-build-02-spec.json`
8. `unified-za-map-always-on-lumiose-02-spec.json`
9. `unified-za-map-always-on-paldea-02-spec.json`
10. `AV_play_02_spec.json`
11. `AV_continue_02_spec.json` after Play passes and releases
12. `BB_map_build_02_spec.json`
13. `BB_list_02_spec.json`
14. `BB_full_list_02_spec.json`
15. `BB_places_02_spec.json`
