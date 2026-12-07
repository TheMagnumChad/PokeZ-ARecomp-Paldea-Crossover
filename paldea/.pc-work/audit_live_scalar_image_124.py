"""Reuse the full image/FP audit and compare all FP-wrapper instructions with reviewed99."""
import json
from pathlib import Path
import re
import runpy

P = Path(r'D:\Games\Paldea\pc-agent-20261114')
old_proof = json.loads((P / 'reports/native-enum-fp-audit-99.json').read_text())
assert old_proof['passed'] and not old_proof['manual_control_flow_review_pending']
source = (P / 'mailbox/audit_private_native_enum_image_99.py').read_text()
replacements = {
    'private/native-enum-runtime-100': 'private/live-scalar-runtime-123',
    'native-enum-runtime-build-100.json': 'live-scalar-runtime-build-123.json',
    'native-enum-image-envelope-99.json': 'live-scalar-image-envelope-124.json',
    'private/native-enum-fp-99': 'private/live-scalar-fp-124',
    'native-enum-fp-shape-99.json': 'live-scalar-fp-shape-124.json',
    'native-enum-disabled-selftest-99.json': 'live-scalar-disabled-selftest-124.json',
}
for old, new in replacements.items():
    assert source.count(old) >= 1, old
    source = source.replace(old, new)
runner = P / 'mailbox/audit_private_live_scalar_image_124.py'
assert not runner.exists()
runner.write_text(source)
runpy.run_path(str(runner), run_name='__main__')

def instructions(path):
    result = []
    for line in path.read_text().splitlines():
        match = re.match(r'\s*([0-9a-f]+):\s+([a-z0-9]+)\s*(.*)', line)
        if not match:
            continue
        op, args = match[2], match[3]
        if '#' in args:
            operands, comment = args.split('#', 1)
            symbol = re.fullmatch(r'\s*[0-9a-f]+\s+<([^>]+)>\s*', comment)
            assert symbol and '[rip' in operands, 'Unclassified relocation; manual review required'
            args, count = re.subn(r'\[rip(?:[+-]0x[0-9a-f]+)?\]',
                                 '[rip:@' + symbol[1] + ']', operands)
            assert count == 1
        if re.search(r'\b[0-9a-f]+\s+<[^>]+>', args):
            assert op.startswith('j') or op in ('call', 'callq'), 'Unexpected address operand'
            args = re.sub(r'\b[0-9a-f]+\s+<([^>]+)>', r'<\1>', args)
        result.append((op, args.strip()))
    assert result
    return result

FP = P / 'private/live-scalar-fp-124'
comparisons = {}
for name in ('callback', 'lua_mod_init', 'host_run_main'):
    before = instructions(P / 'private/native-enum-fp-99' / (name + '.txt'))
    after = instructions(FP / (name + '.txt'))
    same = before == after
    comparisons[name] = {'same_all_instructions_except_symbol_resolved_relocations': same,
                         'previous_instruction_count': len(before), 'current_instruction_count': len(after)}
    if not same:
        (FP / (name + '-review-differences.json')).write_text(json.dumps({
            'before': before, 'after': after}, indent=2) + '\n')
assert all(row['same_all_instructions_except_symbol_resolved_relocations'] for row in comparisons.values()), \
    'FP wrapper differs from reviewed99; inspect private differences before any field run'
proof = json.loads((P / 'reports/live-scalar-fp-shape-124.json').read_text())
assert proof['passed_shape_and_envelope_order']
proof.update(passed=True, manual_control_flow_review_pending=False,
             full_instruction_comparison_to_reviewed_99=comparisons,
             all_normal_refused_closed_paths_rejoin_exact_restore=True,
             fatal_paths_never_resume_guest=True,
             no_added_helpers_before_save_or_after_restore=True,
             callback_closure_has_no_guest_Lua_resume_yield_VM_allocator_or_kernel_switch=True,
             partial_backend_source_and_reset_review='live-scalar-unit-121.json',
             remaining_native_parameter_domain_unproved=True,
             gameplay_enabled=False, offline=True)
(P / 'reports/live-scalar-fp-audit-124.json').write_text(json.dumps(proof, indent=2) + '\n')
print(json.dumps({'passed': True, 'offline': True, 'full_image_and_FP_verified': True,
                  'all_32_original_functions_unchanged': True, 'default_off_selftest_passed': True,
                  'game_started': False, 'gameplay_enabled': False}), flush=True)
