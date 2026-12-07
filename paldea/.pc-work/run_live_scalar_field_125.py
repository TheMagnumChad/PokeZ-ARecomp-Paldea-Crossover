"""Observe one original ZA calculation using five actual Violet field scalars, offline."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import time

sys.dont_write_bytecode = True
P = Path(r'D:\Games\Paldea\pc-agent-20261114')
R = P / 'private/live-scalar-runtime-123'
O = P / 'private/live-scalar-field-125'
assert not O.exists()
for name in ('live-scalar-unit-121.json', 'live-scalar-runtime-build-123.json',
             'live-scalar-image-envelope-124.json', 'live-scalar-disabled-selftest-124.json',
             'live-scalar-fp-audit-124.json'):
    assert json.loads((P / 'reports' / name).read_text())['passed'], name
m = json.loads((R / 'manifest.json').read_text())
calc = m['lua_calculation']
assert all(calc['argument_return'][name] for name in ('argument_return_verified', 'argument_scope_verified'))
assert not any(calc['owned_window'][name] for name in
               ('window_lifetime_verified', 'window_serialization_verified', 'window_context_verified'))
for name, value in calc['authored_staged_sha256'].items():
    assert hashlib.sha256((R / 'runtime' / name).read_bytes()).hexdigest() == value, name

def inventory(root):
    return {str(file.relative_to(root)): (file.stat().st_size, hashlib.sha256(file.read_bytes()).hexdigest())
            for file in root.rglob('*') if file.is_file()}

original = Path(r'D:\Games\PokemonViolet\KarPur\build\profile')
backup = P / 'private/profile-progress-original-01'
original_before, seed_before = inventory(original), inventory(backup)
assert len(original_before) == 7 and original_before == seed_before
O.mkdir()
for name in ('session', 'shots'):
    (O / name).mkdir()
profile = O / 'profile'
shutil.copytree(backup, profile)
shutil.copyfile(P / 'mailbox/private_live_scalar_owner_125.lua', O / 'probe.lua')
(O / 'input.txt').write_text('1200 A 30\n2600 X 10\n3600 B 10\n')
spec = json.loads((P / 'mailbox/native-field-catch-reload-game-spec-03.json').read_text())
command = spec['command']
command[0] = str(R / 'build/karpur.exe')
assert command.count('--profile') == 1
command[command.index('--profile') + 1] = str(profile)
env = {key: value for key, value in os.environ.items()
       if not key.upper().startswith(('LP_', 'TOTK_', 'LARECOMP_', 'LUMIOSE_'))}
env.update(spec['env'])
env.update(TOTK_LUA_MOD_FILE=str(O / 'probe.lua'), TOTK_INPUT_SCRIPT=str(O / 'input.txt'),
           TOTK_SHOTS='1400-2100:700', TOTK_SHOTS_DIR=str(O / 'shots'), LP_EXIT_AFTER_PRESENTS='2400',
           LP_CALCULATION_ARGUMENT_RETURN='1', LP_CALCULATION_INIT='0', LP_CALCULATION_WINDOW='0',
           LP_CALCULATION_OBSERVE='0', LP_SCALAR_PILOT='0', LP_SCALAR_ABI_OBSERVE='0',
           LP_VM_BRIDGE='0', LP_VM_BRIDGE_CORE='0', LP_VM_BRIDGE_HOST_SAMPLE='0',
           LP_FRAME_PROBE='0', LP_POSITION_PROBE='0', LP_DISPATCH_PROBE='0', TOTK_COVERAGE='0',
           KARPUR_WATCH='0', TOTK_READBACK_WATCH='0', TOTK_READBACK_GUARD='0', TOTK_VALUE_SCAN='0',
           TOTK_POKE_SCAN='0', TOTK_POKE='0', TOTK_WATCH_ADDR='0')
assert env['TOTK_BACKGROUND_WINDOW'] == '1' and env['LP_BACKGROUND_DIAGNOSTIC'] == '1'
assert env['TOTK_AUDIO'] == 'none'
author = P / 'mailbox/run_za_judge_observation.py'
source = author.read_text()
namespace = {}
exec(compile(source[:source.index('\nresume=OUT.exists()')], str(author), 'exec'), namespace)
started = time.monotonic()
native = namespace['isolated_run'](command, O / 'session', env, O / 'game.log', 180)
log = (O / 'game.log').read_text(errors='replace')
units = [dict((key, int(value)) for key, value in re.findall(r'(\w+)=(\d+)', line))
         for line in log.splitlines() if 'private field calibration: calls=' in line]
unit_ok = len(units) == 1
if unit_ok:
    unit_ok = all(units[0].get(key) == value for key, value in {
        'calls': 1, 'native_functions': 32, 'original_instructions': 2135, 'live_words': 5,
        'source_rate_lookup': 1, 'controlled_profile': 1, 'full_domain': 0, 'gameplay': 0}.items())
    unit_ok = unit_ok and 0 <= units[0].get('enum', 4) <= 3 and 0 <= units[0].get('rng_draws', 5) <= 4
closed = [dict((key, int(value)) for key, value in re.findall(r'(\w+)=(\d+)', line))
          for line in log.splitlines() if 'calculation arguments: closed=1 ' in line]
close_ok = len(closed) == 1 and all(closed[0].get(key) == value for key, value in {
    'closed': 1, 'claimed': 1, 'completed': 1, 'delivered': 2, 'duplicates': 1,
    'refused': 7, 'callback_writes': 0}.items())
packets = [dict(re.findall(r'(\w+)=(\d+|true|false)', line)) for line in log.splitlines()
           if line.startswith('LP_FIELD_INPUT_PRIVATE ')]
packet_ok = len(packets) == 1
if packet_ok:
    packet = {key: value == 'true' if value in ('true', 'false') else int(value)
              for key, value in packets[0].items()}
    rates = {(int(dev), int(form)): int(rate) for dev, form, rate in re.findall(
        r'\{(\d+)u,(\d+)u,(\d+)u\}', (R / 'runtime/lp_calculation_backend/calibration_rates.h').read_text())}
    key = packet['dev'], packet['form']
    packet_ok = len(rates) == 2 and key in rates and packet['coherent'] == 1 \
        and packet['full_native_fields'] == 39 and packet['gameplay_actions'] == 0
    if key in rates:
        packet['source_native_catch_rate'] = rates[key]
    (O / 'live-inputs-private.json').write_text(json.dumps(packet, indent=2) + '\n')
checks = {
    'exit_clean': native['exit_code'] == 0,
    'rooted_bootstrap_inert': log.count('LP_NATIVE_ENUM rooted=true bootstrap_zero=true one_resume_scope_pending=true gameplay=0') == 1,
    'five_live_words_admitted_before_open': log.count('LP_NATIVE_SCALAR_ADMISSION live_words=5 source_personal_key_supported=true remaining_controls_owned_profile=true full_domain=false gameplay=0') == 1,
    'one_original_native_evaluation_and_no_redraw_on_duplicate': unit_ok,
    'actual_live_packet_supported_by_source_native_personal_adapter': packet_ok,
    'core_closed_at_cap_one_with_zero_VM_writes': close_ok,
    'exact_close_before_same_resume_returns': log.count('LP_NATIVE_ENUM_SCOPE ok=true protected_error=false deliveries=2 refusals=7 duplicate=true exact_close_ack=true closed_before_resume_return=true SDK_queries=0 gameplay=0') == 1,
    'genuine_late_zero_and_hooks_restored': log.count('LP_NATIVE_ENUM_DONE late_zero=true hooks_restored=true closed_before_field_resume_return=true ok=true') == 1,
    'original_seed_and_disposable_save_unchanged': inventory(original) == original_before
        and inventory(backup) == seed_before and inventory(profile) == seed_before,
}
report = {'passed': all(checks.values()), 'offline': True, 'checks': checks, 'native': native,
          'five_actual_source_scalars': True, 'source_native_rate_adapter': True,
          'remaining_parameters_are_controlled_profile': True, 'full_live_domain_proved': False,
          'gameplay_actions': 0, 'callback_VM_writes': 0, 'native_backend_evaluations': len(units),
          'native_rng_draws': units[0].get('rng_draws') if len(units) == 1 else None,
          'live_scalar_values_kept_private': True, 'capture_transactions': 0,
          'all_three_classic_writer_window_proofs_false': True,
          'private_desktop_requested_no_global_input_or_switch': True,
          'renderer_captures': len(list((O / 'shots').glob('*.png'))), 'image_review_pending': True,
          'elapsed_seconds': round(time.monotonic() - started, 3)}
(P / 'reports/live-scalar-field-125.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report), flush=True)
assert report['passed']
