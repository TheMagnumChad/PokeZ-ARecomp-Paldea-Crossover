"""Pin the held replay plans to the private Fix 20 trainer stages."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
TEMP = Path('D:/Games/Paldea/temp')
ET = PRIVATE / 'chatgpt/ET/r1-tf20'
DK = PRIVATE / 'chatgpt/FR/DK/release'
TRDATA = 'world/ik_data/trainer/trdata/trdata_array.bin'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def save(path, value):
    raw = (json.dumps(value, indent=2) + '\n').encode()
    if path.exists():
        if path.read_bytes() != raw:
            raise ValueError(f'Existing artifact differs: {path}')
    else:
        with path.open('xb') as stream:
            stream.write(raw)


def main():
    import BF_spec_lint
    import EW_fix8
    specs = [read(Path(s)) for s in (TEMP/'held-after-yng1-a11.txt').read_text().splitlines()]
    w6 = {}
    for root in PRIVATE.glob('w6t*-r2-tf20'):
        m = read(root/'overlay/overlay-manifest.json')
        w6[m['stage']] = root/'overlay/mods'/m['mod']/'romfs'
    labels = {}
    groups = []
    for i, spec in enumerate(specs, 1):
        cmd = spec['command']
        plans = [read(Path(s)) for s in cmd[cmd.index('--run')+1:]]
        for j, plan in enumerate(plans):
            labels[plan['label']] = f'fr{i:02}' + (f'{j+1}' if len(plans)>1 else '')
        groups.append((spec, plans))

    written = []
    failed = []
    for i, (spec, plans) in enumerate(groups, 1):
        paths = []
        for plan in plans:
            label = labels[plan['label']]
            plan['label'] = label
            if 'qa_save_seed' in plan:
                plan['qa_save_seed'] = labels[plan['qa_save_seed']]
            if plan['stop_frame'] > 15800:
                raise ValueError(f'{label} exceeds stop bound')
            a = plan['w6t_ingredient']
            stage = a['w6t'].removesuffix('-tf7') + '-tf20'
            a['w6t'] = stage
            if 'qa_label' in a:
                a['qa_label'] = label
            rom = w6[stage]
            if 'fix8' in a:
                folder = PRIVATE/('chatgpt/EZ' if a.get('ez_revision') else 'chatgpt/EW-tf8')
                tables = {(rom/TRDATA).relative_to(PRIVATE).as_posix(): digest(rom/TRDATA)}
                receipt = dict(stage=stage, base=stage, fix8=dict(mount_order=EW_fix8.ORDER, tables=tables))
                if 'ez_revision' in a:
                    receipt['ez_revision'] = a['ez_revision']
                pin = folder/(stage+'.json')
                save(pin, receipt)
                a['fix8'] = digest(pin)
            if 'league_sha256' in a:
                release = 'w6t-league-02-tf20' if 'league_stage' in a else 'w6t-league-01-tf20'
                a['league_sha256'] = digest(DK/release/a['league_profile']/'manifest.json')
                if 'league_stage' in a:
                    a['league_stage'] = release
            if 'w25_sha256' in a:
                gate, layout, profile = a['w25_gate'], a['w25_layout'], a['league_profile']
                if a.get('et_combined'):
                    root = ET/f'{profile}-{gate}'
                else:
                    mode = plan.get('w25b')
                    parent = PRIVATE/'w25'
                    parent = parent/'fr'/'-'.join(mode[k] for k in ('choice','olive','esp')) if mode else parent/'r'
                    root = parent/f'{gate}-{layout}-tf20'/profile
                a['w25_sha256'] = digest(root/'manifest.json')
            if 'pg_sha256' in a:
                root = ET/'pg2'/f'{profile}-{gate}' if a.get('et_combined') else PRIVATE/'chatgpt/FR/PG/release'/f'pg-progress-01-tf20-{gate}'/profile
                a['pg_sha256'] = digest(root/'manifest.json')
            path = HERE/f'FR_{label}.json'
            save(path, plan)
            paths.append(path.as_posix())
        cmd = spec['command']
        spec.update(label=f'paldea-fr{i:02}', purpose='Fix 20 trainer replay. ' + spec['purpose'])
        spec.setdefault('env', {})['W6_TALK'] = 'tf20'
        spec['command'] = [('--tf20' if arg == '--tf7' else arg) for arg in cmd[:cmd.index('--run')+1]] + paths
        path = HERE/f'FR_fr{i:02}-spec.json'
        save(path, spec)
        problems, _ = BF_spec_lint.lint_spec(path)
        if problems:
            failed.append((path.name, problems))
        written.append(path.relative_to(HERE.parent).as_posix())
    target = TEMP/'held-after-fix19.txt'
    raw = ('\n'.join(written)+'\n').encode()
    if target.exists() and target.read_bytes() != raw:
        raise ValueError(f'Existing held list differs: {target}')
    if not target.exists():
        with target.open('xb') as stream:
            stream.write(raw)
    print(f'{len(written)} held specs, {len(labels)} plans, {len(failed)} lint failures')
    for name, problems in failed:
        print(name, problems[0])
    return int(bool(failed))


if __name__ == '__main__':
    raise SystemExit(main())
