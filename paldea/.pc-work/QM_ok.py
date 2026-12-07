"""QM: OK_opening rebuilt with QM_text (SV speaker names + Z-A page breaks) as private/qm-ok-ek5-open-01. Static only.

  QM_ok.py --stage | --check | --specs | <plan.json> [--dry-check]     (the sealed ok-ek5-open-01 is untouched; same members + 11-language pld_ek + namelist)
Layer API (select/mount/dry_check/mh17) is OK_opening's, running against the QM stage; register layer name 'QM_ok'.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import OK_opening as OK  # noqa: E402
import QM_text  # noqa: E402

OK.require(OK.VARIANT == '', 'QM_ok covers the Clavell-W24 OK stage only (unset OK_VARIANT)')
BASE_STAGE, OK.STAGE = OK.STAGE, OK.PRIVATE / 'qm-ok-ek5-open-01'
_Orig = OK.Patched


class QPatched(_Orig):
    def __enter__(self):
        E = super().__enter__()
        self.qm = QM_text.install_ek5(E)
        return E

    def __exit__(self, *a):
        self.qm.restore()
        super().__exit__(*a)


OK.Patched = QPatched
select, mount, dry_check, staged, stage, build = OK.select, OK.mount, OK.dry_check, OK.staged, OK.stage, OK.build


def mh17():
    M = OK.mh17()
    M.LAYERS['w6c_ingredient'] = M.LAYERS['w6c_ingredient'] | {'QM_ok'}
    return M


NEW = {'ok-ek5-wake': 'qm-ok-wake', 'ok-ek5-down': 'qm-ok-down', 'ok-ek5-out': 'qm-ok-out'}


def specs():
    import json
    folder = OK.TEMP / 'qm'
    folder.mkdir(parents=True, exist_ok=True)
    out = []
    for old, label in NEW.items():
        OK.require(not (OK.RUNS / label).exists() and not (OK.PRIVATE / 'unified-za-qa' / label).exists(),
                   f'label used: {label}')
        plan = json.loads((OK.TEMP / 'ok' / f'{old}.json').read_bytes())
        spec = json.loads((OK.TEMP / 'ok' / f'{old}-spec.json').read_bytes())
        plan.update(label=label)
        plan['fo_host'] = dict(plan['fo_host'], layers={'w6c_ingredient': 'QM_ok'})
        pp = folder / f'{label}.json'
        pp.write_text(json.dumps(plan, indent=1), encoding='utf-8')
        spec.update(label=label, command=[spec['command'][0], '-B', Path(HERE / 'QM_ok.py').as_posix(), pp.as_posix()],
                    purpose=f'QM text (SV speaker names + page breaks) on {OK.STAGE.name}. ' +
                            spec['purpose'].replace(old, label))
        sp = folder / f'{label}-spec.json'
        sp.write_text(json.dumps(spec, indent=1), encoding='utf-8')
        out.append(sp.as_posix())
    (OK.TEMP / 'qm-ok-specs.txt').write_text(chr(10).join(out) + chr(10), encoding='utf-8')
    return out


if __name__ == '__main__':
    import json
    a = sys.argv[1:]
    if a == ['--stage']:
        print(json.dumps(stage())[:1500])
    elif a == ['--check']:
        print(json.dumps(stage(check=True)))
    elif a == ['--specs']:
        print(chr(10).join(specs()))
    elif a and not a[0].startswith('--'):
        plan = json.loads(Path(a[0]).read_bytes())
        OK.require(plan.get('fo_host', {}).get('layers') == {'w6c_ingredient': 'QM_ok'}, 'QM plans register QM_ok')
        if a[1:] == ['--dry-check']:
            print(json.dumps(dry_check(plan), default=str))
            raise SystemExit(mh17().main(['--check', a[0]]))
        raise SystemExit(mh17().main([a[0]]))
    else:
        raise SystemExit(__doc__)
