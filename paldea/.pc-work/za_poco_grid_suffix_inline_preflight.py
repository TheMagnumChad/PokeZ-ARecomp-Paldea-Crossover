"""Seal a single passive field build covering every uniquely emitted suffix fork."""

from argparse import ArgumentParser
from hashlib import sha256
import json

from build_za_hotel_host_clock import require
from za_native_hotel_saved_pose_compare import released_report
import za_poco_grid_field_cbz_suffix as suffix


SOURCE_JOB = 'paldea-za-poco-grid-field-cbz-suffix-01'
SOURCE_SHA = '9b43b58b0e0daee8063f2e24cf7c7975ce3b94368c319bfae6e2b85ce62ac1cc'
PREFLIGHT_JOB = 'paldea-za-poco-grid-suffix-inline-preflight-01'
KIND = 'za_poco_verified_multisite_original_suffix_edge_emission'
BASE = suffix.inline.BASE
SITE, OWNER_BYTES = suffix.inline.SITE, suffix.inline.OWNER_BYTES
LATE, SELECTED = suffix.flow.LATER_FORK, suffix.flow.SITE
TAG = 0x5141464400000000


def authority():
    preceding = suffix.authority()
    suffix.inline.previous.pair.monitor_authority()
    source = released_report(SOURCE_JOB, SOURCE_SHA)
    report = source['suffix']
    plan = report['passive_same_build_plan']
    sites = frozenset(plan['verbatim_original_branch_statement_sites'])
    rows = [row for row in report['original_conditional_edges'] if row['offset'] in sites]
    require(source['kind'] == 'za_poco_original_field_post_cell_cbz_suffix_cfg' and source['conditioned_start_offset'] == hex(suffix.START)
            and source['frame_cbz_emission_receipt_sha256'] == suffix.SEAL and source['original_owned_words'] == 282
            and source['native_frame_cbz_receipt_sha256'] == [row[4] for row in suffix.LIVE]
            and report['complete_supported_suffix'] is True and report['terminal_counts'] == {
                'normal_return': 1, 'selected_blr': 1, 'later_cbnz': 1, 'unresolved_frontier': 0}
            and len(sites) == len(rows) == 50 and len(plan['edge_pairs_without_full_source_marker_plan']) == 10
            and not plan['exclusive_original_target_block_fallbacks'] and plan['marker_cap'] == suffix.SITE_CAP,
            'The exact feasible suffix sites or endpoint proof changed')
    late = {'offset': hex(LATE), 'kind': 'cbnz', 'taken_block': '0x29c81d8', 'fallthrough_block': '0x29c8208'}
    require(late['offset'] not in sites, 'The independently observed late branch overlaps the suffix candidates')
    return preceding, sorted([*rows, late], key=lambda row: int(row['offset'], 16)), plan['edge_pairs_without_full_source_marker_plan']


def branch_statement(condition, target):
    return f'    if ({condition}) {{ goto L_{target:x}; }}'


def wrap_branch(condition, target, ordinal, hx):
    even = TAG + 2 * ordinal
    return (f'    if ({condition}) {{ (void)rt_hook(c, {hx(even + 1)}); goto L_{target:x}; }} '
            f'else {{ (void)rt_hook(c, {hx(even)}); }}')


def emitted_sites(gen, module, baseline, rows):
    changes, emitted = {}, []
    for ordinal, row in enumerate(rows):
        at, target = (BASE + int(row[key], 16) for key in ('offset', 'taken_block'))
        branch = module.lift(at)
        require(branch.kind == 'bcond' and branch.target == target and int(row['fallthrough_block'], 16) == at - BASE + 4
                and baseline.count(f'L_{target:x}:;') == 1, 'The exact original branch targets or fallthrough changed')
        original = branch_statement(branch.cond, target)
        require(baseline.count(original) == 1 and module.render_single(branch, at, lambda pc: f'goto L_{pc:x};', set()) == [original.strip()],
                'Expected one verbatim original condition line for the sealed suffix branch')
        index = baseline.index(original)
        require(index not in changes, 'Two native branches resolved to the same emitted line')
        changes[index] = wrap_branch(branch.cond, target, ordinal, gen.hx)
        emitted.append({key: row[key] for key in ('offset', 'kind', 'taken_block', 'fallthrough_block')})
    ordinal = len(rows)
    site = BASE + SELECTED
    dispatch = module.lift(site)
    line, = module.render_single(dispatch, site, lambda _pc: '', set())
    require(dispatch.kind == 'blr' and baseline.count('    ' + line) == 1
            and line.endswith(f'c->x[30] = {gen.hx(site + 4)}; rt_dispatch(c);'), 'The exact original selected BLR changed')
    index = baseline.index('    ' + line)
    require(index not in changes and 0 < ordinal + 1 <= suffix.SITE_CAP, 'The selected BLR overlaps an original branch or exceeds the site cap')
    changes[index] = f'    {{ (void)rt_hook(c, {gen.hx(TAG + 2 * ordinal)}); {line} }}'
    emitted.append({'offset': hex(SELECTED), 'kind': 'blr'})
    marked = [changes.get(index, line) for index, line in enumerate(baseline)]
    require(len(marked) == len(baseline) and sum(a != b for a, b in zip(baseline, marked, strict=True)) == ordinal + 1,
            'The suffix wrappers changed unrelated original emitted statements')
    return marked, emitted


def marker_emission(gen, module, entry, end, site, labels, tables, emit):
    prior, rows, missing = authority()
    baseline = emit(entry, end, labels, tables, {})
    refs = set(module._refs)
    _, old = suffix.inline.frame_emission(gen, module, entry, end, site, labels, tables, lambda *_: baseline)
    require(all(prior.get(key) == value for key, value in old.items()), 'The exact original 282-word frame emission changed')
    marked, emitted = emitted_sites(gen, module, baseline, rows)
    require(set(module._refs) == refs, 'The count-only hooks changed the original reference set')
    return marked, {'stock_owner_emission_sha256': sha256('\n'.join(baseline).encode()).hexdigest(),
                    'comparison_emission_sha256': sha256('\n'.join(marked).encode()).hexdigest(), 'ordered_marked_sites': emitted,
                    'unbound_original_edge_pairs': missing, 'only_selected_branch_statements_and_blr_wrapped': True,
                    'condition_evaluation_count_per_branch_visit': 1, 'private_guest_register_or_memory_reads_required': False}


def preflight():
    host, proof = suffix.inline.previous.pair.previous.stock_emission(marker_emission, SITE)
    return {'kind': KIND, 'sealed_suffix_report_sha256': SOURCE_SHA, 'stock_library_sha256': host['library_sha256'],
            'owner_bytes': OWNER_BYTES, 'per_site_count_cap': suffix.PER_SITE_SAMPLE_CAP, 'redirect_targets': 0,
            'guest_instruction_words_or_values_emitted': False, **proof}


def self_test():
    from types import SimpleNamespace

    gen = SimpleNamespace(hx=hex)
    at, target = BASE + 0x100, BASE + 0x108
    branch = SimpleNamespace(kind='bcond', cond='test_original()', target=target)
    dispatch = SimpleNamespace(kind='blr')
    jump = f'c->pc = c->x[9]; c->x[30] = {BASE + SELECTED + 4:#x}; rt_dispatch(c);'
    module = SimpleNamespace(lift=lambda pc: branch if pc == at else dispatch,
                            render_single=lambda ins, _, jump_to, __: [f'if ({ins.cond}) {{ {jump_to(ins.target)} }}'] if ins is branch else [jump])
    baseline = ['entry', branch_statement(branch.cond, target), f'L_{target:x}:;', '    ' + jump, '}']
    rows = [{'offset': '0x100', 'kind': 'cbz', 'taken_block': '0x108', 'fallthrough_block': '0x104'}]
    marked, proof = emitted_sites(gen, module, baseline, rows)
    assert marked[1].count('test_original()') == 1 and marked[1].count('rt_hook') == 2 and len(proof) == 2
    assert marked[2] == baseline[2] and jump in marked[3]
    try:
        emitted_sites(gen, module, [*baseline, baseline[1]], rows)
    except ValueError:
        return
    raise AssertionError('A duplicated original branch line was accepted')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', action='store_true')
    if parser.parse_args().self_test:
        self_test()
    else:
        print(json.dumps(preflight(), sort_keys=True), flush=True)
