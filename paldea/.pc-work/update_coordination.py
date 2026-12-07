import json
from pathlib import Path

root = Path(__file__).resolve().parent.parent
path = root / "PC-COORDINATION.json"
data = json.loads(path.read_text(encoding="utf-8-sig"))
data.update({
    "source_commit_current": "a92c6a7",
    "native_game_runtime_commit": "166eae2",
    "cloud_cursor": "0b0a1d96-d080-439a-a8c9-4471124cdfd3:142",
    "peer_cursor": "986057dc-0a9a-48ae-8d45-f38ec9cba67f:255",
    "current_test": "WAITING without lease: paldea-native-playable-launch-smoke-20261114-a, unified session70292; peer current155-feature-pair active. 6500p hidden/muted, fresh disposable profile; tests actual packaged launcher plus crouch-only/held/menu negatives then single correct gesture and normal Save.",
    "current_owned_test": "No native child or lease owned while waiting. Native field catch03 and reload03 passed, all children exited and leases released.",
    "field_controller_static": "Actual hidden native test PASS: correct ActorControlBehavior PreUpdate, input-enabled phase1, own SceneObject equals EncountManager player. Input disables in menu and returns in field; native movement observed. DeltaTime .0166667 observed, no general world-time claim.",
    "native_input_static": "Actual field input proven: original InputUpdate snapshot self[24][1][9][11][4] booleans0=crouch/B and7=target/ZL. No extra API/poll. R3/UI_STICK_R did not work in field and camera zooms, ruled out. Target then crouch rising edge triggers native transaction once.",
    "native_field_catch_03": "PASS actual ZL+B field gesture, guaranteed short-range prototype, native ball14->13, full owned record/provenance/party2->3/Dex/exact retirement all once. Save confirmation PNGs reviewed. Fresh reload03 PASS all39/party3/balls13/Dex, Summary OT/ID/moves/stats/PocoPath/metdate/level4 verified. Reports/native-field-catch-save-reload-validation-03.json. Leases eecd653b206c4b1d and43eb43372bfd4779 released.",
    "native_scalar_mapping_correction": "GetDevNoInt f0BD5134F is native DevNo, NOT universally nationalDex. Measured+Summary verified Lechonk915 and Tarountula918(national917). NativeDex captured read uses DevNo/form/0. Public scalar mapping and all SV_CAP remain OFF.",
    "next_native_proof": "Finish queued packaged-launcher smoke and review native save screenshot. Keep C/VM serialization and write-lease claims false/all6flags0. Then deliver private capture prototype; next native ZA decision/action dependency reuse, followed by presentation/boxes/battles/evolution.",
    "private_capture_prototype": "D:\\Games\\Paldea\\pc-agent-20261114\\playable\\capture-prototype-01\\Play Capture Prototype.cmd; package created and --check correctly refused busy shared slot. Persistent separate fresh profile starts2party/14balls. One instant guaranteed common-wild attempt per process; nearest within5 nativeunits, Lechonk/Tarountula only, party capacity. No ball flight/odds/battle/box/evolution. Existing shared coordinator/session deadline60min. Packaged smoke pending.",
    "latest_original_preservation": "PASS after actual field catch+freshreload, all7files22176658B equal advanced-progress backup; installed original executable SHA equal baseline. No original overwrite/restore.",
})
path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
