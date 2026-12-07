"""Run one separately staged failed-decision transaction control under the shared slot."""
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
P = Path(r'D:\Games\Paldea\pc-agent-20261114')
PACKAGE = P / 'private/failed-decision-package-116'
sys.path.insert(0, str(PACKAGE))
import play

def inventory(root):
    result = {}
    for file in root.rglob('*'):
        st = file.lstat()
        assert not file.is_symlink() and not getattr(st, 'st_file_attributes', 0) & 0x400
        if file.is_file():
            result[str(file.relative_to(root))] = (st.st_size, hashlib.sha256(file.read_bytes()).hexdigest())
    return result

prepared = json.loads((P / 'mailbox/failed-decision-fixture-prepared-116.json').read_text())
assert prepared['prepared'] and not prepared['native_odds_or_RNG_used']
out = P / 'private/failed-decision-live-116'
profile = PACKAGE / 'profile'
assert not out.exists() and not profile.exists()
out.mkdir()
original = Path(r'D:\Games\PokemonViolet\KarPur\build\profile')
playable = P / 'playable/native-prototype-02'
seed = P / 'private/profile-progress-original-01'
original_before = inventory(original)
playable_before = inventory(playable / 'profile')
seed_before = inventory(seed)
assert len(seed_before) == 7
baseline_script_hash = hashlib.sha256((playable / 'capture.lua').read_bytes()).hexdigest()
shutil.copytree(seed, profile)
assert inventory(profile) == seed_before
_, config_path = play.prepare_spec(profile, hidden=True)
session = config_path.parent
shots = session / 'shots'
shots.mkdir()
validated = json.loads((P / 'private/combined-capture-launch-smoke-56c/result.json').read_text())
assert validated['passed'] and validated['present_limit'] == 8000
input_path = session / 'input.txt'
input_path.write_bytes((Path(validated['session']) / 'input.txt').read_bytes())
config = json.loads(config_path.read_text())
config['extra_env'] = {'LP_EXIT_AFTER_PRESENTS': '8000', 'TOTK_INPUT_SCRIPT': str(input_path),
                       'TOTK_SHOTS': '3500-7500:500', 'TOTK_SHOTS_DIR': str(shots)}
config_path.write_text(json.dumps(config, indent=2) + '\n')
author = P / 'mailbox/run_za_judge_observation.py'
helper = author.read_text()
namespace = {}
exec(compile(helper[:helper.index('\nresume=OUT.exists()')], str(author), 'exec'), namespace)
started = time.monotonic()
native = namespace['isolated_run']([str(play.PYTHON), str(PACKAGE / 'run_session.py'), str(config_path)],
                                   session, dict(os.environ), out / 'launcher.log', 360)
log = (session / 'game.log').read_text(errors='replace')
public = [line for line in log.splitlines() if 'LP_FIELD_CATCH' in line and '_PRIVATE_' not in line]
expected = 'LP_FIELD_CATCH status=failed_spent fixture_decision=false native_odds=false debit_calls=1 stamp_calls=0 storage_calls=0 dex_calls=0 retirement_calls=0 wild_fields=39 party_fields=39 wild_and_party_and_dex_unchanged=true ball_debit_confirmed=true retry=false'
checks = {
    'exit_clean': native['exit_code'] == 0,
    'one_complete_spent_ball_failure': log.count(expected) == 1,
    'no_success_or_indeterminate_capture': not any('status=stopped' in line or 'status=committed' in line or 'status=awaiting_retirement' in line for line in public),
    'crouch_only_negative': any('crouch=true aim=false' in line for line in public),
    'fresh_target_crouch_gesture_observed': sum('status=button held=true' in line for line in public) >= 2,
    'party_evolve_installed_without_operation': 'LP_PARTY_EVOLVE installed' in log and 'LP_PARTY_EVOLVE_QUEUED ' not in log and 'LP_PARTY_EVOLVE_REFUSED' not in log,
    'original_and_playable_and_seed_profiles_preserved': inventory(original) == original_before and inventory(playable / 'profile') == playable_before and inventory(seed) == seed_before,
    'playable_capture_source_preserved': hashlib.sha256((playable / 'capture.lua').read_bytes()).hexdigest() == baseline_script_hash,
}
report = {
    'passed': all(checks.values()), 'checks': checks,
    'native': native, 'session': str(session),
    'authored_deterministic_failed_decision_fixture': True, 'native_odds_or_rng_used': False,
    'gameplay_native_debit_count': 1 if checks['one_complete_spent_ball_failure'] else None,
    'gameplay_provenance_storage_dex_retirement_count': 0 if checks['one_complete_spent_ball_failure'] else None,
    'actual_wild_and_party_39_field_comparisons_unchanged': checks['one_complete_spent_ball_failure'],
    'normal_save_confirmation_review_pending': True, 'fresh_reload_not_tested': True,
    'private_profile_files_unchanged': inventory(profile) == seed_before,
    'renderer_captures': len(list(shots.glob('*.png'))), 'image_review_pending': True,
    'playable_package_or_capabilities_promoted': False,
    'elapsed_seconds': round(time.monotonic() - started, 3),
}
(P / 'reports/failed-decision-live-116.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report), flush=True)
assert report['passed']
