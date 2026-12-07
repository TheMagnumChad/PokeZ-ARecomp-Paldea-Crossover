"""LF: derive the -tf22 specs (per-NPC trainer names, IE_tf21.md) from the IE -tf21 specs.

  LF_specs.py     write D:/Games/Paldea/temp/lf/specs/*, lf-replacements.txt (old -> new), lint every spec

Static: reads D: stage manifests, writes new spec/plan/pin files only. A spec whose -tf22 stage is not built yet is
listed as 'not generated'. Never runs a game. Labels: ieNN -> lfNN (same length).
"""
import json
from pathlib import Path

from FR_specs import TRDATA, digest, read

HERE = Path(__file__).resolve().parent
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
TEMP = Path('D:/Games/Paldea/temp')
SRC = TEMP / 'ie'
OUT = TEMP / 'lf/specs'
ET = PRIVATE / 'chatgpt/ET/r1-tf22'
DK = PRIVATE / 'chatgpt/FR/DK/release'


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def relabel(old):
    return 'lf' + old[2:] if old.startswith('ie') else old


def pins(plan, w6):
    import EW_fix8
    a = plan['w6t_ingredient']
    stage = a['w6t'].removesuffix('-tf21') + '-tf22'
    a['w6t'] = stage
    if 'qa_label' in a:
        a['qa_label'] = plan['label']
    if 'fix8' in a:
        folder = PRIVATE / ('chatgpt/EZ' if a.get('ez_revision') else 'chatgpt/EW-tf8')
        rom = w6[stage]
        receipt = dict(stage=stage, base=stage, fix8=dict(
            mount_order=EW_fix8.ORDER, tables={(rom / TRDATA).relative_to(PRIVATE).as_posix(): digest(rom / TRDATA)}))
        if 'ez_revision' in a:
            receipt['ez_revision'] = a['ez_revision']
        pin = folder / (stage + '.json')
        if not pin.exists():
            write(pin, receipt)
        elif read(pin) != receipt:
            raise ValueError(f'Existing pin differs: {pin}')
        a['fix8'] = digest(pin)
    if 'league_sha256' in a:
        second = 'league_stage' in a
        release = f'w6t-league-0{2 if second else 1}-tf22'
        a['league_sha256'] = digest(DK / release / a['league_profile'] / 'manifest.json')
        if second:
            a['league_stage'] = release
    profile, gate = a.get('league_profile'), a.get('w25_gate')
    if 'w25_sha256' in a:
        if a.get('et_combined'):
            root = ET / f'{profile}-{gate}'
        else:
            mode = plan.get('w25b')
            parent = PRIVATE / 'w25'
            parent = parent / 'fr' / ('-'.join(mode[k] for k in ('choice', 'olive', 'esp')) + ('-iu' if mode.get('iu') else '')) if mode else parent / 'r'
            root = parent / f'{gate}-{a["w25_layout"]}-tf22' / profile
        a['w25_sha256'] = digest(root / 'manifest.json')
    if 'pg_sha256' in a:
        root = (ET / 'pg2' / f'{profile}-{gate}' if a.get('et_combined')
                else PRIVATE / 'chatgpt/FR/PG/release' / f'pg-progress-01-tf22-{gate}' / profile)
        a['pg_sha256'] = digest(root / 'manifest.json')


def one(source, w6):
    spec = read(source)
    cmd = spec['command']
    at = next(i for i, s in enumerate(cmd) if s.endswith('.json'))
    paths = []
    for path in cmd[at:]:
        plan = read(Path(path))
        plan['label'] = relabel(plan['label'])
        if 'qa_save_seed' in plan:
            plan['qa_save_seed'] = relabel(plan['qa_save_seed'])
        for value in plan.values():
            if isinstance(value, dict) and value.get('label', '').startswith('ie'):
                value['label'] = plan['label']
        if 'w6t_ingredient' in plan and plan['w6t_ingredient'].get('w6t'):
            pins(plan, w6)
        target = OUT / f'{plan["label"]}.json'
        write(target, plan)
        paths.append(target.as_posix())
    spec['label'] = 'paldea-' + relabel(spec['label'].removeprefix('paldea-'))
    spec['purpose'] = 'LF -tf22 (per-NPC trainer names). ' + spec['purpose'].removeprefix('IE -tf21 (stock pre-battle call). ')
    spec.setdefault('env', {})['W6_TALK'] = 'tf22'
    spec['command'] = ['--tf22' if s == '--tf21' else s for s in cmd[:at]] + paths
    return spec


IU = ('W25b_iu-mizu', 'W25b_iu-ghost', 'W25b_iu-normal', 'W25b_jf-nrm')   # IU / JF gym specs (W25b_run.py, -tf21)


def iu_one(name, w6):
    """The W25b IU/JF control re-pinned to the -tf22 `-iu` stages (labels lf-iu-*, lf-jf-*)."""
    spec = read(HERE / f'{name}-spec.json')
    plan = read(HERE / f'{name}.json')
    plan['label'] = 'lf-' + plan['label']
    plan['w6t_ingredient']['qa_label'] = plan['label']
    pins(plan, w6)
    plan['w25_purpose'] = plan['w25_purpose'].replace('-tf21: talk battles make the stock pre-battle call (IE_tf21.md).',
                                                      '-tf22: per-NPC trainer names on top of -tf21 (IE_tf21.md, LF).')
    target = OUT / f'{plan["label"]}.json'
    write(target, plan)
    spec['label'] = 'paldea-unified-za-' + plan['label']
    spec['purpose'] = 'LF -tf22 (per-NPC trainer names). ' + spec['purpose']
    spec.setdefault('env', {})['W6_TALK'] = 'tf22'
    spec['command'] = ['--tf22' if s == '--tf21' else s for s in spec['command'][:-1]] + [target.as_posix()]
    return spec, OUT / f'{plan["label"]}-spec.json'


def main():
    import BF_spec_lint
    OUT.mkdir(parents=True, exist_ok=True)
    w6 = {}
    for root in PRIVATE.glob('w6t*-r2-tf22'):
        manifest = root / 'overlay/overlay-manifest.json'
        if manifest.exists():
            m = read(manifest)
            w6[m['stage']] = root / 'overlay/mods' / m['mod'] / 'romfs'
    lines, ok = [], 0
    for source in sorted(SRC.glob('ie*-spec.json')):
        name = relabel(source.name.removesuffix('-spec.json'))
        target = OUT / f'{name}-spec.json'
        try:
            spec = one(source, w6)
        except (OSError, KeyError, ValueError) as error:
            lines.append(f'{source.as_posix()} -> {target.as_posix()}  # not generated: {type(error).__name__} {str(error)[:90]}')
            continue
        write(target, spec)
        problems, _ = BF_spec_lint.lint_spec(target)
        ok += not problems
        lines.append(f'{source.as_posix()} -> {target.as_posix()}' + (f'  # held: {problems[0]}'[:200] if problems else ''))
    for name in IU:
        old = HERE / f'{name}-spec.json'
        try:
            spec, target = iu_one(name, w6)
        except (OSError, KeyError, ValueError) as error:
            lines.append(f'{old.as_posix()} -> not generated: {type(error).__name__} {str(error)[:90]}')
            continue
        write(target, spec)
        problems, _ = BF_spec_lint.lint_spec(target)
        ok += not problems
        lines.append(f'{old.as_posix()} -> {target.as_posix()}' + (f'  # held: {problems[0]}'[:200] if problems else ''))
    (TEMP / 'lf/lf-specs-pairs.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(len(lines), 'specs,', ok, 'lint-clean,', sum('not generated' in l for l in lines), 'not generated')


if __name__ == '__main__':
    main()
