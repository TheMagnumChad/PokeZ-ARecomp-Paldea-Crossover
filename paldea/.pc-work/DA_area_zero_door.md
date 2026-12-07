# DA · Area Zero doors

DA connects CE’s Zero Gate descent to W4Z’s `p1_az0b`. The lead owns the native replay and must stage `W4Z_w4z-az-st01-spec.json` first.

The completed W4Z overlay manifest was absent at the initial check. The door leaf and combined registry can stage independently. The replay will attach that leaf to copied W4Z scene roots after checking the sealed overlay. The W4 world height query reported a void at the exterior Zero Gate and along its approach. The DA replay uses a small private collision floor at that door.

## Static result

`D:/Games/Paldea/pc-agent-20261114/private/chatgpt/CE/doors-02` is staged. Its manifest SHA-256 is `f0df0c544809888045c9420bed4d1cdd973179da66d363d5ba1d030c85c62ee1`. The `area-zero-descent` pair links `ce_door10a` in `p1_cezg` to `w4z_az_land01` in `p1_az0b`. The landing door and its ExitPoint share (2207.94, 9.212, −2890.41) at yaw 0.50265. The combined registry uses the stock outdoor row as the Area Zero donor.

The manifest retains W4Z’s exterior return and all three story-gated rim descents as volume records. Research stations and Zero Lab remain room stubs. The two existing Mesagoza replays still resolve their sealed `doors-01` candidate. [Warp source](W4Z_warp_records.json)

CE’s four fixtures and stage check passed. The static inspection decoded both GluePlugin links and the exact landing ExitPoint. A synthetic W4Z overlay exercised both copied root aliases, the leaf attachment, and the path collision check. [CE generator](CE_transitions.py)

## Lead run order

1. Finish the W4Z stage and confirm the `p1_az0b` overlay manifest is present. It was absent during DA’s static check. [W4Z staging spec](W4Z_w4z-az-st01-spec.json)
2. Run the BF-linted `da-zero-gate-a01` replay. It uses 17 captures, stops at frame 17,200, and allows 3,600 seconds. The replay hard-links non-scene world and W4Z assets read-only and uses private copies of patched scenes and the save. [DA replay spec](DA_da-zero-gate-a01-spec.json) · [Input plan](DA_da-zero-gate-a01.json)
3. Look for ordered root reads `p1_wrld → p1_cezg → p1_az0b → p1_cezg → p1_wrld`, a landing near the recorded pose, and resumed player control after both crossings. The replay returns via the paired landing door. The recorded exterior return and rim volumes still need native event hookups. The scripted walk timings and rendering await native verification.
