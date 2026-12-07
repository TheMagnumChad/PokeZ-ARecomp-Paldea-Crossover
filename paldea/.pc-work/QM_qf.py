"""QM: QF_estate (Nemona's estate + beach battle) over the QM bases -> private/qm-qf-estate-01. Static only.

  QM_qf.py --stage | --check | --specs      (specs: qm-qf-walk / qm-qf-est / qm-qf-bch = the qf-ek5-* plans on this stage)
  QM_qf.py <plan.json> [--dry-check]        (spec command; layer name 'QM_qf'; env QF_VARIANT=warp|bch as QF)
Needs QM_ok.py --stage and QM_pk.py --stage first. QF_estate.Patched derives from PK.Patched, which QM_pk has already given the
QM text build, so importing QM_pk before QF_estate is the whole patch.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import QM_pk  # noqa: E402,F401  (must come first: retargets OK/PK stages and their Patched classes)
import QF_estate as QF  # noqa: E402

PK = QF.PK
QF.STAGE = QF.PRIVATE / 'qm-qf-estate-01'
NEW = {'qf-ek5-walk': 'qm-qf-walk', 'qf-ek5-est': 'qm-qf-est', 'qf-ek5-bch': 'qm-qf-bch'}
select, mount, dry_check, staged, stage, build = QF.select, QF.mount, QF.dry_check, QF.staged, QF.stage, QF.build


def mh17():
    M = QF.mh17()
    M.LAYERS['w6c_ingredient'] = M.LAYERS['w6c_ingredient'] | {'QM_qf'}
    return M


def specs():
    folder = QF.TEMP / 'qm'
    folder.mkdir(parents=True, exist_ok=True)
    out = []
    for old, label in NEW.items():
        QF.require(not (QF.RUNS / label).exists() and not (QF.PRIVATE / 'unified-za-qa' / label).exists(),
                   f'label used: {label}')
        plan = json.loads((QF.TEMP / 'qf' / f'{old}.json').read_bytes())
        spec = json.loads((QF.TEMP / 'qf' / f'{old}-spec.json').read_bytes())
        plan.update(label=label)
        plan['fo_host'] = dict(plan['fo_host'], layers={'w6c_ingredient': 'QM_qf'})
        pp = folder / f'{label}.json'
        pp.write_text(json.dumps(plan, indent=1), encoding='utf-8')
        spec.update(label=label, command=[spec['command'][0], '-B', Path(HERE / 'QM_qf.py').as_posix(),
                                          pp.as_posix()],
                    purpose=f'QM text (SV speaker names + page breaks) on {QF.STAGE.name}. ' +
                            spec['purpose'].replace(old, label))
        sp = folder / f'{label}-spec.json'
        sp.write_text(json.dumps(spec, indent=1), encoding='utf-8')
        out.append(sp.as_posix())
    (QF.TEMP / 'qm-qf-specs.txt').write_text('\n'.join(out) + '\n', encoding='utf-8')
    return out


def main(argv):
    if argv == ['--stage']:
        print(json.dumps(stage(), default=str)[:1500])
        return 0
    if argv == ['--check']:
        print(json.dumps(stage(check=True)))
        return 0
    if argv == ['--specs']:
        print('\n'.join(specs()))
        return 0
    path = Path(argv[0])
    plan = json.loads(path.read_bytes())
    QF.require(plan.get('fo_host', {}).get('layers') == {'w6c_ingredient': 'QM_qf'}, 'QM plans register QM_qf')
    if argv[1:] == ['--dry-check']:
        print(json.dumps(dry_check(plan), default=str))
        return mh17().main(['--check', str(path)])
    if argv[1:]:
        raise SystemExit(__doc__)
    return mh17().main([str(path)])


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
