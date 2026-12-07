"""Emit fresh, statically linted RD replacements from the read-only lead queue."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

import BF_spec_lint as lint


HERE = Path(__file__).resolve().parent
TEMP = Path('D:/Games/Paldea/temp')
OUTPUT = TEMP / 'rd-qm3'
TEXT = lint.PRIVATE / 'rd-text'
TOWNS = {'dt-cortondo-a02': 'dt-rd-cortondo-01', 'dt-levincia-a01': 'dt-rd-levincia-01'}
W25_RUNNERS = {
    'ET_replay', 'EY_replay', 'HD_run', 'HH_run', 'HL_run', 'HR_run', 'HS_run', 'KT_esp_run',
    'LP_run', 'OZ_run', 'PG_progression', 'W25_run', 'W25b_run', 'W25_glaseado', 'W25M_run',
}


def ingredient(plan):
    return plan.get('w6t_ingredient') or plan.get('w24_sv_ingredient', {}).get('base', {})


def read_queue():
    entries = []
    queue = dict.fromkeys((TEMP / 'lead-q2.txt').read_text(encoding='utf-8-sig').splitlines())
    for line in queue:
        if not line.strip():
            continue
        source = Path(line)
        spec = lint.read_object(source)
        plans = {}
        for index, arg in enumerate(spec.get('command', [])):
            if arg.lower().endswith('.json'):
                path = Path(spec['cwd']) / arg
                if path.is_file():
                    obj = lint.read_object(path)
                    if 'label' in obj:
                        plans[index] = obj
        entries.append((source, spec, plans))
    return entries


def update_labels(obj, replacements):
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key in ('label', 'qa_label', 'qa_save_seed') and isinstance(value, str):
                obj[key] = replacements.get(value, value)
            else:
                update_labels(value, replacements)
    elif isinstance(obj, list):
        for item in obj:
            update_labels(item, replacements)


def write(path, obj):
    payload = json.dumps(obj, indent=2, ensure_ascii=False) + '\n'
    if path.exists() and path.read_text(encoding='utf-8') != payload:
        raise ValueError(f'Existing RD output differs: {path}')
    path.write_text(payload, encoding='utf-8')


def replacements():
    picked, skipped = [], []
    labels = {}
    for source, spec, plans in read_queue():
        runner = next((Path(a).stem for a in spec.get('command', []) if a.endswith('.py')), None)
        hashes = {ingredient(p)['w25_sha256'] for p in plans.values() if 'w25_sha256' in ingredient(p)}
        dt = [p['dt_town_ingredient'] for p in plans.values() if 'dt_town_ingredient' in p]
        if hashes and runner not in W25_RUNNERS:
            if runner != 'W6T_trainers':
                raise ValueError(f'Unknown runner with W25 metadata: {runner}')
            skipped.append(f'{source.as_posix()} -> unchanged (W6T runner does not mount W25)')
            continue
        if not hashes and not dt:
            if runner in ('DK_run', 'DW_run'):
                skipped.append(f'{source.as_posix()} -> unchanged (DK/DW release only, no W25 bank)')
            continue
        if len(hashes) > 1:
            raise ValueError(f'Spec uses multiple W25 sources: {source}')
        root = TEXT / next(iter(hashes))[:12] if hashes else None
        if root and not (root / 'manifest.json').is_file():
            skipped.append(f'{source.as_posix()} -> blocked (no verified variant for {root.name})')
            continue
        if any(value['release'] not in TOWNS for value in dt):
            skipped.append(f'{source.as_posix()} -> blocked (unmapped DT release)')
            continue
        picked.append((source, spec, plans, root, dt))
        for plan in plans.values():
            old = plan['label']
            if old not in labels:
                # HR validates its route-family prefix. Keep all new paths short.
                prefix = old[:5] + 'q' if old.startswith(('hr-k-', 'rr-k-', 'qr-k-')) else 'rdq'
                labels[old] = f'{prefix}{len(labels) + 1:03d}'

    OUTPUT.mkdir(exist_ok=True)
    mappings, notes = [], []
    totals = Counter()
    for source, spec, plans, root, dt in picked:
        old_slot = spec['label']
        spec['label'] = 'rdq-' + old_slot
        if root:
            env = spec.setdefault('env', {})
            env.update(QM_TEXT='1', RD_W25_TEXT=root.as_posix(),
                       RD_W25_SHA256=hashlib.sha256((root / 'manifest.json').read_bytes()).hexdigest())
        if dt:
            spec.setdefault('env', {})['QM_DT'] = '1'
            for value in dt:
                value['release'] = TOWNS[value['release']]
        expected_seeds = set()
        for index, plan in plans.items():
            update_labels(plan, labels)
            if seed := plan.get('qa_save_seed'):
                expected_seeds.add(seed)
            path = OUTPUT / f"{plan['label']}.json"
            write(path, plan)
            spec['command'][index] = path.as_posix()
        if root:
            index = next(i for i, arg in enumerate(spec['command']) if arg.endswith('.py'))
            spec['command'].insert(index, (HERE / 'RD_w25_text.py').as_posix())
        path = OUTPUT / f"{spec['label']}-spec.json"
        write(path, spec)
        problems, warnings = lint.lint_spec(path)
        pending = []
        for problem in problems[:]:
            match = re.fullmatch(r'missing seed (\S+); stage its private main save and receipt first', problem)
            if match and match[1] in expected_seeds and match[1] in labels.values():
                problems.remove(problem)
                pending.append(match[1])
        totals['specs'] += 1
        totals['errors'] += bool(problems)
        totals['pending'] += bool(pending)
        notes.extend(f'{path.name}: {message}' for message in problems + warnings)
        notes.extend(f'{path.name}: run predecessor {seed} first' for seed in pending)
        suffix = ' [lint blocked]' if problems else (' [after predecessor]' if pending else '')
        mappings.append(f'{source.as_posix()} -> {path.as_posix()}{suffix}')

    header = [
        'RD replacements in queue order. [after predecessor] requires the mapped predecessor save and receipt.',
        'W25, W25b, ET, HH and HS supply the sealed gym banks. OO-s01..s14 use the tf22 W25 bank under the OO model layer.',
        'DK/DW admission routes start battles directly. tf22 trainer names use LF; QM applies to W25 dialogue rows.',
        'DT variants were built via QM_run.py and DT3_settlements.py for Cortondo and Levincia.',
        f"{totals['specs']} replacements, {totals['errors']} lint errors, {totals['pending']} pending predecessors.",
        '',
    ]
    (TEMP / 'rd-replacements.txt').write_text('\n'.join(header + mappings + skipped) + '\n', encoding='utf-8')
    (TEMP / 'rd-lint.txt').write_text('\n'.join(notes) + '\n', encoding='utf-8')
    return totals


if __name__ == '__main__':
    counts = replacements()
    print(dict(counts))
    sys.exit(bool(counts['errors']))
