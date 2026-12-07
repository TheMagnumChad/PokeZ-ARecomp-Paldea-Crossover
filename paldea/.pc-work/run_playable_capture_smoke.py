"""One hidden integration run of the packaged manual launcher path, under the shared lease."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
P = Path(r"D:\Games\Paldea\pc-agent-20261114")
PACKAGE = P / "playable/capture-prototype-01"
sys.path.insert(0, str(PACKAGE))
import play


def inventory(root):
    rows = {}
    for f in root.rglob("*"):
        stat = f.lstat()
        assert not f.is_symlink() and not getattr(stat, "st_file_attributes", 0) & 0x400
        if f.is_file():
            rows[str(f.relative_to(root))] = (stat.st_size, hashlib.sha256(f.read_bytes()).hexdigest())
    return rows


out = P / "private/playable-launch-smoke-01"
profile = P / "private/profile-playable-launch-smoke-01"
assert not out.exists() and not profile.exists()
out.mkdir()
before = inventory(PACKAGE / "profile")
shutil.copytree(P / "private/profile-progress-original-01", profile)
assert inventory(profile) == before

# Exercise real launcher containment and inherited-diagnostic removal without a game call.
for forbidden in (Path(r"D:\Games\PokemonViolet\KarPur\build\profile"), PACKAGE):
    try:
        play.require_private_profile(forbidden)
    except ValueError:
        pass
    else:
        raise AssertionError("Forbidden profile admitted")
os.environ.update(LP_EXIT_AFTER_PRESENTS="1", TOTK_INPUT_SCRIPT="bad-inherited-script", TOTK_AUDIO="none", PALDEA_PROFILE_ROOT="bad-profile")
clean = play.clean_environment()
assert not any(k in clean for k in ("LP_EXIT_AFTER_PRESENTS", "TOTK_INPUT_SCRIPT", "TOTK_AUDIO", "PALDEA_PROFILE_ROOT", "LP_BACKGROUND_DIAGNOSTIC"))
assert all(clean[k] == "0" for k in ("LP_VM_BRIDGE", "LP_VM_BRIDGE_CORE", "LP_VM_BRIDGE_HOST_SAMPLE", "LP_VM_BRIDGE_VM_SERIALIZED"))

_, config_path = play.prepare_spec(profile, hidden=True)
config = json.loads(config_path.read_text())
session = config_path.parent
shots = session / "shots"
shots.mkdir()
input_path = session / "input.txt"
input_path.write_text("3000 A 30\n5500 B 60\n5900 B 200\n5960 ZL 60\n6200 X 30\n6600 ZL 140\n6680 B 60\n7400 ZL 140\n7480 B 60\n8200 X 30\n8600 R 30\n9000 A 30\n")
config["extra_env"] = {"LP_EXIT_AFTER_PRESENTS": "6500", "TOTK_INPUT_SCRIPT": str(input_path),
                       "TOTK_SHOTS": "3500-6300:400", "TOTK_SHOTS_DIR": str(shots)}
config_path.write_text(json.dumps(config, indent=2) + "\n")
with (out / "launcher.log").open("w") as log:
    result = subprocess.run([sys.executable, str(PACKAGE / "run_session.py"), str(config_path)],
                            stdout=log, stderr=subprocess.STDOUT, timeout=330,
                            creationflags=subprocess.CREATE_NO_WINDOW)
assert result.returncode == 0
lines = (session / "game.log").read_text(errors="replace").splitlines()
public = [x for x in lines if "LP_FIELD_CATCH" in x and "_PRIVATE_" not in x]
buttons = [x for x in public if "status=button" in x]
assert any("crouch=true aim=false" in x for x in buttons), "Missing crouch-only negative control"
held = [i for i, x in enumerate(public) if "status=button held=true" in x]
debit = [i for i, x in enumerate(public) if "status=awaiting_retirement debit_calls=1 stamp_calls=1 storage_calls=1 dex_calls=1 retirement_calls=1" in x]
assert len(held) >= 2 and len(debit) == 1 and debit[0] > held[-1], "Held crouch then aim must not catch"
assert any("crouch=false aim=false" in x for x in public[held[0]+1:held[-1]]), "Gesture must be released/rearmed"
assert sum("status=committed native_field_gesture_triggered=true" in x for x in public) == 1
assert not any("status=stopped" in x for x in public)
assert inventory(PACKAGE / "profile") == before, "Playable user's profile changed during hidden test"
report = {"passed": True, "packaged_script_path_used": True, "session": str(session),
          "profile_containment_controls": 2, "inherited_diagnostic_controls": 5,
          "crouch_without_target_ignored": True, "adding_target_while_crouch_held_ignored": True,
          "one_successful_fresh_gesture": True, "all_native_capture_operations_once": True,
          "native_exit_code": 0, "present_limit": 6500, "user_playable_profile_unchanged": True,
          "normal_save_screenshot_review_pending": True, "probe_lines": public}
(out / "result.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps(report), flush=True)
