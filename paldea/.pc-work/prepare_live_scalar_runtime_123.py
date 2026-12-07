"""Stage and build a default-off private scalar calibration from cached sources only."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

sys.dont_write_bytecode = True
P = Path(r'D:\Games\Paldea\pc-agent-20261114')
S = P / 'private/argument-source-4705c78'
B = P / 'private/live-scalar-backend-121'
O = P / 'private/live-scalar-runtime-123'
assert not O.exists()
for name in ('live-scalar-unit-121.json', 'native-lua-return-entry-97.json',
             'native-enum-runtime-build-100.json', 'native-enum-live-110c.json'):
    evidence = json.loads((P / 'reports' / name).read_text(encoding='utf-8-sig'))
    assert evidence.get('passed', evidence.get('passed_bounded_audit')), name
unit = json.loads((P / 'reports/live-scalar-unit-121.json').read_text())
assert unit['unit']['supported_cases'] == 8 and unit['unit']['refusal_controls'] == 21
assert unit['original_native_bodies_unchanged'] and not unit['full_live_domain_proved']
scope = json.loads((B / 'controlled-profile-scope.json').read_text())
assert scope['remaining_controls_and_configuration_are_owned_observation_profile']
assert not scope['gameplay_and_runtime_promotion']
# Seal local subprocess Git configuration without changing user or machine settings.
os.environ['GIT_NO_LAZY_FETCH'] = '1'
os.environ['GIT_TERMINAL_PROMPT'] = '0'
config_count = int(os.environ.get('GIT_CONFIG_COUNT', '0'))
os.environ[f'GIT_CONFIG_KEY_{config_count}'] = 'protocol.allow'
os.environ[f'GIT_CONFIG_VALUE_{config_count}'] = 'never'
os.environ['GIT_CONFIG_COUNT'] = str(config_count + 1)
sys.path.insert(0, str(S))
from tools.prepare_lua_calculation import prepare, backend_bundle_sha256, MODES, ARGUMENT_PROOFS, WINDOW_PROOFS, BINDINGS_FILE
from tools import calculation_schema

names = ('cpu.h', 'simd.h', 'simd_fp.h', 'memory.h', 'cases.h',
         'jump_tables.h', 'native.inc', 'cases.inc', 'calibration_rates.h')
files = {name: (B / name).read_bytes() for name in names}
assert files['native.inc'] == (P / 'private/native-enum-backend-100/native.inc').read_bytes()
schema_path = B / 'schema.json'
schema = json.loads(schema_path.read_text())
assert schema['id'] == 3 and schema['request_cap'] == 1 and len(schema['inputs']) == 5
schema_header = calculation_schema.header(schema)
# Unit121 exercises the complete owned reset and pure-data evaluator. These proofs
# cover this private controlled experiment, not a live donor builder or gameplay.
(B / 'readiness.json').write_text(json.dumps({
    'schema_version': 2, 'owned_initializer_verified': True, 'evaluator_verified': True,
    'request_schema_verified': True,
    'request_schema_sha256': hashlib.sha256(schema_path.read_bytes()).hexdigest(),
}, indent=2) + '\n')
bundle = {BINDINGS_FILE: (B / 'bindings.c').read_bytes(),
          **{'lp_calculation_backend/' + name: data for name, data in files.items()}}
(B / 'argument-contract.json').write_text(json.dumps({
    'schema_version': 1, 'argument_return_verified': True, 'argument_scope_verified': True,
    'schema_header_sha256': hashlib.sha256(schema_header).hexdigest(),
    'backend_bundle_sha256': backend_bundle_sha256(bundle),
}, indent=2) + '\n')

def inventory(root):
    values = {}
    for file in root.rglob('*'):
        stat = file.lstat()
        assert not file.is_symlink() and not getattr(stat, 'st_file_attributes', 0) & 0x400
        if file.is_file():
            values[str(file.relative_to(root))] = (stat.st_size, hashlib.sha256(file.read_bytes()).hexdigest())
    return values

original = Path(r'D:\Games\PokemonViolet\KarPur\build\profile')
backup = P / 'private/profile-progress-original-01'
before = inventory(original)
assert len(before) == 7 and before == inventory(backup)
started = time.monotonic()
m = prepare(P / 'private/frame-probe-01/manifest.json', S, O,
            abi=P / 'private/scalar-abi-verified-03.json',
            backend_contract=B / 'readiness.json', bindings=B / 'bindings.c',
            backend_files=[(name, B / name) for name in names],
            request_schema=schema_path, argument_contract=B / 'argument-contract.json')
assert not any(m['lua_calculation']['owned_window'][name] for name in WINDOW_PROOFS)
assert all(m['lua_calculation']['argument_return'][name] for name in ARGUMENT_PROOFS)
assert all(m['run']['environment'][name] == '0' for name in MODES)
assert (O / 'runtime/lp_calculation_backend/native.inc').read_bytes() == files['native.inc']
profile = P / 'private/live-scalar-profile-123'
assert not profile.exists()
shutil.copytree(backup, profile)
for key in ('build', 'run'):
    argv = m[key]['argv']
    argv[argv.index('--profile') + 1] = str(profile)
CC = P / 'private/toolchain-unlinked-ucrt64-smoke-01'
m['build']['environment']['KARPUR_UCRT'] = str(CC)
m['private_scalar_calibration_review'] = {
    'unit': 'live-scalar-unit-121.json', 'original_functions': 32, 'original_instructions': 2135,
    'five_source_scalars_and_explicit_source_rate_adapter': True,
    'remaining_controls_are_owned_profile': True, 'full_live_parameter_domain_proved': False,
    'gameplay_or_product_enabled': False, 'callback_VM_writes': 0,
    'argument_scope_is_one_rooted_nonyielding_current_native_C_frame': True,
    'no_VM_wide_writer_lease': True, 'same_resume_exact_close_required': True,
    'backend_uses_only_owned_memory_and_existing_OS_entropy': True,
    'matching_final_image_and_FP_audit_required_before_field_run': True,
    'offline_Git_protocols_disabled': True,
}
(O / 'manifest.json').write_text(json.dumps(m, indent=2) + '\n')
env = {key: value for key, value in os.environ.items()
       if not key.upper().startswith(('LP_', 'TOTK_', 'LARECOMP_', 'LUMIOSE_'))}
env.update(m['build']['environment'])
temp = O / 'temp'
temp.mkdir()
for key in ('TEMP', 'TMP', 'TMPDIR'):
    env[key] = str(temp)
env['PATH'] = str(CC / 'bin') + os.pathsep + env.get('PATH', '')
steps = {}

def step(name, argv, cwd, timeout):
    tick = time.monotonic()
    with (O / 'reports' / (name + '.stdout.txt')).open('w') as out, \
         (O / 'reports' / (name + '.stderr.txt')).open('w') as err:
        child = subprocess.run(argv, cwd=cwd, env=env, stdout=out, stderr=err,
                               timeout=timeout, creationflags=subprocess.CREATE_NO_WINDOW)
    steps[name] = {'exit_code': child.returncode, 'elapsed_seconds': round(time.monotonic() - tick, 3)}
    print(json.dumps({'stage': name, **steps[name]}), flush=True)
    assert child.returncode == 0, name + ' failed; inspect private local logs'

runtime = O / 'runtime'
step('strict-private-units', [str(CC / 'bin/clang.exe'), '-std=gnu17', '-fsyntax-only',
     '-Wall', '-Wextra', '-Werror', '-Wno-unused-label', '-mavx2', '-mfma', '-mbmi2',
     '-isystem', str(runtime)] + [str(runtime / name) for name in
     ('lp_calculation_backend.c', 'lp_lua_calculation_native.c', 'lp_lua_calculation.c', 'lp_calculation.c')], O, 60)
assert not (O / 'reports/strict-private-units.stderr.txt').read_text().strip()
step('verify', m['build_wrapper']['verify_argv'], m['build_wrapper']['cwd'], 150)
step('build', m['build_wrapper']['build_argv'], m['build_wrapper']['cwd'], 360)
assert inventory(original) == before == inventory(backup) == inventory(profile)
scope['compiled_or_run'] = True
scope['private_unit_and_default_off_runtime_verified'] = True
(B / 'controlled-profile-scope.json').write_text(json.dumps(scope, indent=2) + '\n')
report = {'passed': True, 'offline': True, 'source_commit': '4705c78', 'steps': steps,
          'native_functions': 32, 'original_instructions': 2135, 'live_input_words': 5,
          'all_modes_off': True, 'argument_proofs_limited_to_one_rooted_nonyielding_scope': True,
          'all_three_classic_window_proofs_false': True, 'callback_VM_writes': 0,
          'game_started': False, 'original_and_private_profiles_preserved': True,
          'matching_image_FP_selftest_pending': True, 'full_live_field_domain_proven': False,
          'remaining_parameters_are_owned_profile': True, 'gameplay_enabled': False,
          'elapsed_seconds': round(time.monotonic() - started, 3)}
(P / 'reports/live-scalar-runtime-build-123.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report), flush=True)
