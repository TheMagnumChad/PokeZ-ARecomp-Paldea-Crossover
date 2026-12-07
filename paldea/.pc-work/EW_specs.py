"""Prepare eligible W6T Fix 8 stages and statically check their held specs."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from EW_fix8 import ORDER, PRIVATE, STAGE, check_party

HERE = Path(__file__).resolve().parent
TEMP = Path('D:/Games/Paldea/temp')


def write_new(path, body):
    if path.exists():
        if path.read_bytes() != body:
            raise ValueError(f'Existing output differs: {path}')
    else:
        path.write_bytes(body)


def encoded(data):
    return (json.dumps(data, indent=1) + '\n').encode()


def main():
    stages = {}
    for manifest in PRIVATE.glob('w6t*-tf7/overlay/overlay-manifest.json'):
        stage = json.loads(manifest.read_bytes())['stage']
        path, = manifest.parent.rglob('trdata_array.bin')
        stages[stage] = path

    eligible = []
    for name in (TEMP/'held-after-yng1-a10.txt').read_text(encoding='utf-8-sig').splitlines():
        source = HERE.parent/name
        spec = json.loads(source.read_bytes())
        command = spec['command']
        plan_path = Path(command[-1])
        plan = json.loads(plan_path.read_bytes())
        value = plan['w6t_ingredient']
        stage = value['w6t']
        table = stages[stage]
        body = table.read_bytes()
        try:
            check_party(body)
        except ValueError as exc:
            print(f'HOLD {source.stem}: {str(exc)[:150]}', flush=True)
            continue
        if Path(command[2]).name != 'W6T_trainers.py':
            raise ValueError(f'Additional trainer layers require validation for {source}')
        record = encoded({'stage': stage.replace('-tf7','-tf8'), 'base': stage,
                          'fix8': {'mount_order': ORDER, 'tables': {table.relative_to(PRIVATE).as_posix():
                                    hashlib.sha256(body).hexdigest()}}})
        STAGE.mkdir(parents=True, exist_ok=True)
        write_new(STAGE/(stage+'.json'), record)
        value['fix8'] = hashlib.sha256(record).hexdigest()
        plan['label'] = plan['label'].replace('-tf7','-tf8')
        next_plan = plan_path.with_name(plan_path.name.replace('-tf7','-tf8'))
        next_spec = source.with_name(source.name.replace('-tf7','-tf8'))
        write_new(next_plan, encoded(plan))
        command[-1] = next_plan.as_posix()
        spec['label'] = spec['label'].replace('-tf7','-tf8')
        spec['purpose'] = 'EW Fix 8 mounts verified W16 after W12. ' + spec['purpose']
        write_new(next_spec, encoded(spec))
        dry = [a if a != '--run' else '--dry-check' for a in command]
        result = subprocess.check_output(dry, cwd=HERE)
        if json.loads(result)['mount_order'] != ORDER:
            raise ValueError(f'Mount order changed for {next_plan}')
        subprocess.run([sys.executable,'-B',str(HERE/'BF_spec_lint.py'),str(next_spec)],check=True,
                       stdout=subprocess.DEVNULL)
        eligible.append(next_spec.relative_to(HERE.parent).as_posix())
    write_new(TEMP/'held-after-yng1-a11.txt', ('\n'.join(eligible)+'\n').encode())


if __name__ == '__main__':
    main()
