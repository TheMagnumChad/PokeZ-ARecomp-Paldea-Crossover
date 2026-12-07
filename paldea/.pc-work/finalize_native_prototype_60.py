"""Mark the isolated playable bundle validated only after its native and combined gates pass."""
import hashlib,json
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
package=P/'playable/native-prototype-02'
read=lambda name:json.loads((P/name).read_text())
cancel=read('reports/party-native-evolution-51g-cancel.json')
success=read('reports/party-native-evolution-51h-success.json')
cancel_reload=read('reports/party-native-evolution-reload-53b-cancel.json')
success_reload=read('reports/party-native-evolution-reload-53c-success.json')
capture=read('private/combined-capture-launch-smoke-56c/result.json')
combined=read('reports/combined-evolution-launch-smoke-57.json')
combined_reload=read('reports/party-native-evolution-reload-53d-combined.json')
assert all(r['passed'] for r in (cancel,success,cancel_reload,success_reload,capture,combined,combined_reload))
assert combined_reload['combined_launcher_source'] and combined_reload['checks']['fresh_process_record_39_fields_exact']
assert all(r['checks']['normal_menu_destroy_finishes_before_event_admission'] for r in (cancel,success))
assert all(r.get('native_save_confirmation_visually_reviewed') for r in (cancel,success))
assert not capture['normal_save_screenshot_review_pending']
assert not combined['normal_save_renderer_review_pending']
assert all(not r['renderer_visual_review_pending'] for r in (cancel_reload,success_reload))
manifest=read('playable/native-prototype-02/local-manifest.json')
assert cancel['script_sha256']==success['script_sha256']==manifest['party_evolution_source_sha256']
assert hashlib.sha256((package/'capture.lua').read_bytes()).hexdigest()==manifest['capture_sha256']
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
def inv(root):
    return {str(f.relative_to(root)):(f.stat().st_size,sha(f)) for f in root.rglob('*') if f.is_file()}
assert inv(Path(r'D:\Games\PokemonViolet\KarPur\build\profile'))==inv(P/'private/profile-progress-original-01')
assert inv(package/'profile')==inv(P/'playable/capture-prototype-01/profile')
manifest.update(combined_package_regression_pending=False,
    validated_scope='Existing one-catch v4 prototype plus native party Evolve; normal level route tested, condition-specific routes not yet verified',
    native_evolution_same_session_cancel_reopen_success_save=True,
    native_evolution_cancellation_and_success_fresh_reload_39_fields=True)
(package/'local-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
report={
    'passed':True,'package':str(package),
    'capture_negative_controls_and_once_native_transaction_passed':True,
    'native_party_evolution_cancel_and_success_passed':True,
    'native_menu_destroy_precedes_each_evolution_request':True,
    'same_session_cancel_reopen_successful_retry_passed':True,
    'cancellation_and_success_fresh_reload_39_fields_exact':True,
    'native_save_confirmations_and_menu_results_visually_reviewed':True,
    'original_and_both_playable_profiles_preserved':True,
    'all_tests_hidden_muted_internal_input_only':True,
    'global_input_or_desktop_focus_control':False,
    'ZA_native_capture_odds_flight_real_time_battle_or_Mega_in_this_build':False,
    'full_backport_complete':False,
}
(P/'reports/native-prototype-integrated-validation-60.json').write_text(json.dumps(report,indent=2)+'\n')
with (package/'README.txt').open('a') as out:
    out.write('\nValidation: real Evolve cancellation, reopened offer, successful retry, normal Save and fresh reload of 39 native fields passed.\n')
    out.write('The normal level route is tested. Other condition-specific evolution routes remain unverified.\n')
print(json.dumps(report),flush=True)
