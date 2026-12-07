"""Create EZ controls only after the effective TrainerData passes EW admission."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import EZ_w16 as ez
from EW_specs import HERE, TEMP, encoded, write_new


def digest(body):
    return hashlib.sha256(body).hexdigest()


def main():
    import W16_mount
    if W16_mount.OVERLAY.resolve() != ez.REV.resolve():
        raise ValueError('Select the EZ revision with W16_OVERLAY')
    ez.check(ez.REV, ())
    pin = digest((ez.REV/'overlay-manifest.json').read_bytes())
    pins = {}
    validated = set()
    for path in sorted(ez.tables()):
        body = path.read_bytes()
        checksum = digest(body)
        if checksum not in validated:
            ez.ew.check_party(body)
            validated.add(checksum)
        pins[path.relative_to(ez.ew.PRIVATE).as_posix()] = checksum
    held = TEMP/'held-after-yng1-a11.txt'
    existing = set(held.read_text(encoding='utf-8-sig').splitlines())
    pending = []
    waiting = []
    for name in (TEMP/'held-after-yng1-a10.txt').read_text(encoding='utf-8-sig').splitlines():
        if name.replace('-tf7', '-tf8') in existing:
            continue
        source = HERE.parent/name
        spec = json.loads(source.read_bytes())
        command = spec['command']
        for index, arg in enumerate(command):
            if not arg.endswith('.json'):
                continue
            old = Path(arg)
            plan = json.loads(old.read_bytes())
            value = plan['w6t_ingredient']
            stage = value['w6t']
            manifest = encoded(dict(stage=stage+'-ez', base=stage, ez_revision=pin,
                                    fix8=dict(mount_order=ez.ew.ORDER, tables=pins)))
            directory = ez.ew.PRIVATE/'chatgpt/EZ'
            directory.mkdir(exist_ok=True)
            write_new(directory/(stage+'.json'), manifest)
            plan['label'] += '-ez'
            if plan.get('qa_save_seed', '').endswith('-tf7'):
                plan['qa_save_seed'] += '-ez'
            value.update(fix8=digest(manifest), ez_revision=pin)
            if 'qa_label' in value:
                value['qa_label'] = plan['label']
            new = old.with_stem(old.stem+('-ez-continue' if 'qa_save_seed' in plan else '-ez'))
            write_new(new, encoded(plan))
            command[index] = new.as_posix()
        spec['env']['W16_OVERLAY'] = ez.REV.as_posix()
        spec['label'] += '-ez'
        suffix = '-ez-continue-spec.json' if 'qa_save_seed' in plan else '-ez-spec.json'
        dest = source.with_name(source.name.replace('-spec.json',suffix))
        write_new(dest, encoded(spec))
        result = subprocess.run([sys.executable, '-B', str(HERE/'BF_spec_lint.py'), str(dest)],
                                capture_output=True, text=True)
        if result.returncode:
            expected = f"missing seed {plan.get('qa_save_seed')}; stage its private main save and receipt first"
            if result.stdout.strip() != expected:
                raise ValueError(f'{dest.name}: {result.stdout[:300]} {result.stderr[:200]}')
            waiting.append(plan['label'])
        pending.append(dest.relative_to(HERE.parent).as_posix())
    if len(pending) != 23:
        raise ValueError(f'Expected 23 EZ specs, found {len(pending)}')
    with held.open('ab') as out:
        for name in pending:
            if name not in existing:
                out.write((name+'\n').encode())
    print(f'{len(validated)} distinct TrainerData tables verified, {len(pending)} specs linted')
    print(f'{len(waiting)} awaiting predecessor saves: {waiting}')


if __name__ == '__main__':
    main()

