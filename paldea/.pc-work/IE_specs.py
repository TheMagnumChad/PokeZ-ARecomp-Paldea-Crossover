"""IE: derive the -tf21 specs (stock pre-battle call, IE_tf21.md) from the held -tf20 (FR) and story specs.

  IE_specs.py       write D:/Games/Paldea/temp/ie/*, ie-replacements.txt and ie-ready.txt, then lint every spec

Static: reads sealed D: stage manifests and writes new spec/plan/pin files only. Rerunnable; a spec whose stage is
missing is listed as not ready. Never runs a game.
"""
import json
from pathlib import Path

from FR_specs import TRDATA, digest, read

HERE = Path(__file__).resolve().parent
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
TEMP = Path('D:/Games/Paldea/temp')
OUT = TEMP / 'ie'
ET = PRIVATE / 'chatgpt/ET/r1-tf21'
DK = PRIVATE / 'chatgpt/FR/DK/release'


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def new_label(old):
    return 'ie' + old[2:] if old.startswith('fr') else 'ie-' + old


def pins(plan, w6):
    """Re-pin one FR plan to the -tf21 stages (the same fields FR_specs pins)."""
    import EW_fix8
    a = plan['w6t_ingredient']
    stage = a['w6t'].removesuffix('-tf20') + '-tf21'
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
        release = f'w6t-league-0{2 if second else 1}-tf21'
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
            parent = parent / 'fr' / '-'.join(mode[k] for k in ('choice', 'olive', 'esp')) if mode else parent / 'r'
            root = parent / f'{gate}-{a["w25_layout"]}-tf21' / profile
        a['w25_sha256'] = digest(root / 'manifest.json')
    if 'pg_sha256' in a:
        root = (ET / 'pg2' / f'{profile}-{gate}' if a.get('et_combined')
                else PRIVATE / 'chatgpt/FR/PG/release' / f'pg-progress-01-tf21-{gate}' / profile)
        a['pg_sha256'] = digest(root / 'manifest.json')


def fr_one(source, w6):
    spec = read(source)
    cmd = spec['command']
    at = next(i for i, s in enumerate(cmd) if s.endswith('.json'))
    name = source.name.removeprefix('FR_').removesuffix('-spec.json')
    paths = []
    for path in cmd[at:]:
        plan = read(Path(path))
        plan['label'] = new_label(plan['label'])
        if 'qa_save_seed' in plan:
            plan['qa_save_seed'] = new_label(plan['qa_save_seed'])
        pins(plan, w6)
        target = OUT / f'{plan["label"]}.json'
        write(target, plan)
        paths.append(target.as_posix())
    spec['label'] = f'paldea-{new_label(name)}'
    spec['purpose'] = 'IE -tf21 (stock pre-battle call). ' + spec['purpose'].removeprefix('Fix 20 trainer replay. ')
    spec.setdefault('env', {})['W6_TALK'] = 'tf21'
    spec['command'] = ['--tf21' if s == '--tf20' else s for s in cmd[:at]] + paths
    return spec


def story_one(source):
    """EK5 / GC: the same control on the -tf21 stage (the stage module picks it from W6_TALK)."""
    spec = read(source)
    plan = read(Path(spec['command'][-1]))
    plan['label'] = 'ie-' + plan['label']
    for value in plan.values():
        if isinstance(value, dict) and 'label' in value:
            value['label'] = plan['label']
    target = OUT / f'{plan["label"]}.json'
    write(target, plan)
    spec['label'] = f'paldea-{plan["label"]}'
    spec['purpose'] = 'IE -tf21 (stock pre-battle call). ' + spec['purpose']
    spec.setdefault('env', {})['W6_TALK'] = 'tf21'
    spec['command'] = spec['command'][:-1] + [target.as_posix()]
    return spec


def main():
    import BF_spec_lint
    OUT.mkdir(exist_ok=True)
    w6 = {}
    for root in PRIVATE.glob('w6t*-r2-tf21'):
        manifest = root / 'overlay/overlay-manifest.json'
        if manifest.exists():
            m = read(manifest)
            w6[m['stage']] = root / 'overlay/mods' / m['mod'] / 'romfs'
    sources = [(HERE.parent / s) for s in (TEMP / 'held-after-fix19.txt').read_text().split()]
    sources += [HERE / f'{n}-spec.json' for n in ('EK5_ek5-a', 'EK5_ek5-b', 'GC_gc-a01')]
    lines, status = [], {}
    for source in sources:
        old = source.relative_to(HERE.parent).as_posix()
        name = source.name.removesuffix('-spec.json')
        name = new_label(name.removeprefix('FR_')) if name.startswith('FR_') else 'ie-' + name.split('_', 1)[1]
        target = OUT / f'{name}-spec.json'
        try:
            spec = fr_one(source, w6) if source.name.startswith('FR_') else story_one(source)
        except (OSError, KeyError) as error:
            status[target.name] = f'not ready: {type(error).__name__} {error}'
            lines.append(f'{old} -> {target.as_posix()}  # not generated: stage missing')
            continue
        write(target, spec)
        problems, _ = BF_spec_lint.lint_spec(target)
        status[target.name] = f'lint: {problems[0]}' if problems else 'ok'
        lines.append(f'{old} -> {target.as_posix()}' + (f'  # held: {problems[0]}'[:200] if problems else ''))
    lines.insert(0, '.pc-work/W6C_w6c-yng1-a21b-spec.json -> .pc-work/W6C_w6c-yng1-a23i-spec.json')
    (TEMP / 'ie-replacements.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    problems, _ = BF_spec_lint.lint_spec(HERE / 'W6C_w6c-yng1-a23i-spec.json')
    status['W6C_w6c-yng1-a23i-spec.json'] = f'lint: {problems[0]}' if problems else 'ok'
    first = [('Distan row, a21b Spinarak party; menu call', HERE / 'W6C_w6c-yng1-a23i-spec.json'),
             ('Gym leader Katy (Cortondo, DK League); FIRST TEST OF THE CALL-ONLY KEY on a bare talk row',
              OUT / 'ie09-spec.json'),
             ('Nemona battle (SV opening, stand-in party); menu call on the battle pick', OUT / 'ie-ek5-a-spec.json'),
             ('EC DLC trainer', OUT / 'ie12-spec.json'),
             ('stand-in while item 4 is blocked: mainland W6T trainer replay, not a DLC trainer', OUT / 'ie01-spec.json')]
    status.setdefault('ie01-spec.json', 'missing')
    ready = ['IE -tf21 first batch, lead slot (hidden, muted, private save copy, ordinary lock). Verify before the rest.']
    ready += [f'{i}. {path.as_posix()}  [{what}; {status.get(path.name, "missing")}]'
              for i, (what, path) in enumerate(first, 1)]
    ready.append('Item 4 needs the W4D area stage claude2/w4-staging/p1_dk1b (missing since FR; heavy W4D_dlc_world job).')
    (TEMP / 'ie-ready.txt').write_text('\n'.join(ready) + '\n', encoding='utf-8')
    bad = {k: v for k, v in status.items() if v != 'ok'}
    print(len(status), 'specs,', len(status) - len(bad), 'ok')
    for k, v in bad.items():
        print(k, v[:220])


if __name__ == '__main__':
    if __import__('sys').argv[1:] == ['--tf22']:
        old = 'W6C_w6c-yng1-a23i'
        new = 'W6C_w6c-yng1-is22'
        plan = read(HERE / (old + '.json'))
        plan['label'] = plan['label'].replace('a23i', 'is22')
        plan['w6c_ingredient']['w6c'] = 'paldea-w6-trainers-20b-tf22'
        write(HERE / (new + '.json'), plan)
        spec = read(HERE / (old + '-spec.json'))
        spec['label'] = spec['label'].replace('a23i', 'is22')
        spec['command'][-1] = spec['command'][-1].replace(old, new)
        spec['purpose'] = 'Check the Youngster intro against a23i with only a private schoolkid asset alias named sub_004. Expect Distan the Rich Boy.'
        write(HERE / (new + '-spec.json'), spec)
    else:
        main()
