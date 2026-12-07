"""Compile and exercise the prepared private adapter using the cached compiler only.

Run only through the shared-slot runner after a compiler/unit release.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

sys.dont_write_bytecode = True
P = Path(r'D:\Games\Paldea\pc-agent-20261114')
U = P / 'private/live-scalar-unit-121'
B = P / 'private/live-scalar-backend-121'
O = U / 'validation'
REPORT = P / 'reports/live-scalar-unit-121.json'
assert not O.exists() and not REPORT.exists()
assert json.loads((B / 'controlled-profile-scope.json').read_text())['gameplay_and_runtime_promotion'] is False
readiness = (B / 'readiness.json').read_bytes()
assert not json.loads(readiness)['evaluator_verified']
assert not json.loads(readiness)['owned_initializer_verified']
original = (P / 'private/native-enum-backend-100/native.inc').read_bytes()
assert (B / 'native.inc').read_bytes() == original
assert (U / 'lp_calculation_backend/native.inc').read_bytes() == original
assert (U / 'driver.c').read_bytes() == (P / 'mailbox/live_scalar_unit_121.c').read_bytes()
O.mkdir()
temp = O / 'temp'
temp.mkdir()
compiler = P / 'private/toolchain-unlinked-ucrt64-smoke-01/bin/clang.exe'
assert compiler.is_file()
env = dict(os.environ)
env['PATH'] = str(compiler.parent) + os.pathsep + env.get('PATH', '')
for name in ('TEMP', 'TMP', 'TMPDIR'):
    env[name] = str(temp)
started = time.monotonic()
report = {'passed': False, 'offline': True, 'game_started': False,
          'runtime_staged': False, 'gameplay_enabled': False,
          'full_live_domain_proved': False,
          'remaining_parameters_are_controlled_profile': True}
try:
    exe = O / 'live-scalar-unit.exe'
    command = [str(compiler), '-O2', '-std=gnu17', '-Wall', '-Wextra', '-Werror',
               '-Wno-unused-label', '-mavx2', '-mfma', '-mbmi2',
               '-I', str(U), '-I', str(U / 'lp_calculation_backend'),
               str(U / 'driver.c'), str(U / 'entropy.c'), '-lbcrypt', '-o', str(exe)]
    (O / 'compile-command.json').write_text(json.dumps(command, indent=2) + '\n')
    build = subprocess.run(command, cwd=U, env=env, capture_output=True,
                           timeout=90, creationflags=subprocess.CREATE_NO_WINDOW)
    (O / 'compile.stdout.txt').write_bytes(build.stdout)
    (O / 'compile.stderr.txt').write_bytes(build.stderr)
    report['compiler_exit_code'] = build.returncode
    report['zero_compile_warnings'] = not build.stderr.strip()
    assert build.returncode == 0 and not build.stderr.strip(), 'Private compile failed; inspect local logs'
    trial = subprocess.run([str(exe)], cwd=U, env=env, capture_output=True,
                           timeout=15, creationflags=subprocess.CREATE_NO_WINDOW)
    (O / 'unit.stdout.txt').write_bytes(trial.stdout)
    (O / 'unit.stderr.txt').write_bytes(trial.stderr)
    report['unit_exit_code'] = trial.returncode
    assert trial.returncode == 0 and not trial.stderr.strip(), 'Private unit failed; inspect local logs'
    result = json.loads(trial.stdout)
    assert result['passed'] and result['supported_cases'] == 8
    assert result['refusal_controls'] == 21 and result['hp_sensitivity']
    assert result['native_functions'] == 32 and result['original_instructions'] == 2135
    assert not result['full_live_domain'] and not result['gameplay']
    assert (B / 'readiness.json').read_bytes() == readiness
    assert (B / 'native.inc').read_bytes() == original
    assert (U / 'lp_calculation_backend/native.inc').read_bytes() == original
    report.update(passed=True, unit=result, original_native_bodies_unchanged=True,
                  readiness_flags_unchanged_and_false=True,
                  original_native_body_sha256=hashlib.sha256(original).hexdigest(),
                  raw_game_data_and_generated_components_private_D_only=True)
except Exception as error:
    report['error'] = type(error).__name__ + ': ' + str(error)
finally:
    report['elapsed_seconds'] = round(time.monotonic() - started, 3)
    REPORT.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report), flush=True)
if not report['passed']:
    raise SystemExit(1)
