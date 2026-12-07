"""SD: KL's mh-28 sv-camera capture plan on the NS house route (qj-ek5-nemob: SV Mom + Nemona, same input/captures).
Thin wrapper over KL_run (same host, same rules), with the camera test layer switched to NS_house.
  SD_run.py <plan.json>          run (needs built+smoked za-mh-28; NS_VARIANT=qjnemo in env)
  SD_run.py --check <plan.json>  static
  SD_run.py --specs              write sd-ns-t01 / sd-ns-a01 plans+specs (D:/Games/Paldea/temp/sd) + sd-new-specs.txt
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import KL_run as K  # noqa: E402

K.LAYERS = {'w6c_ingredient': 'NS_house'}
LABELS = {'trace': 'sd-ns-t01', '1': 'sd-ns-a01'}
TEMP = Path('D:/Games/Paldea/temp')
BASE, SBASE = TEMP / 'qj' / 'qj-ek5-nemob.json', TEMP / 'qj' / 'qj-ek5-nemob-spec.json'


def specs():
    base, sbase = json.loads(BASE.read_bytes()), json.loads(SBASE.read_bytes())
    folder = TEMP / 'sd'
    folder.mkdir(parents=True, exist_ok=True)
    out = []
    for mode, label in LABELS.items():
        K.require(not (K.run.QA / label).exists() and not (K.run.PRIVATE / 'runs' / label).exists(), f'{label} used')
        plan = {k: v for k, v in base.items() if k != 'fo_host'}
        plan.update(label=label, svc_host={'module': 'sv-camera', 'env': {K.SVC_ENV: mode}, 'log_prefix': '[sv-camera]',
                                           'layers': dict(K.LAYERS)}, w7_arrival_env={K.ARRIVAL_ENV: '1'})
        pp = folder / f'{label}.json'
        pp.write_text(json.dumps(plan, indent=1), encoding='utf-8')
        spec = dict(sbase, label=label,
                    command=[sbase['command'][0], '-B', (HERE / 'SD_run.py').as_posix(), pp.as_posix()],
                    purpose=f'SD: SV house camera on the NS route. Same input and capture frames as qj-ek5-nemob '
                            f'(f4220..f9900) for side-by-side frames; za-mh-28 sv-camera {K.SVC_ENV}={mode} + '
                            f'{K.ARRIVAL_ENV}=1. '
                            + ('trace: no pose write; pin pose sink (candidate that moves with RSTICK f6000).'
                               if mode == 'trace' else
                               'apply: pose computed/logged (pose writes only if SVC_POSE_PINNED=1 in a later revision). '
                               'Needs SD_merge.md revision (pose sink, FOV, collision) to change the picture.'))
        sp = folder / f'{label}-spec.json'
        sp.write_text(json.dumps(spec, indent=1), encoding='utf-8')
        out.append(sp.as_posix())
    (TEMP / 'sd-new-specs.txt').write_text('\n'.join(out) + '\n', encoding='utf-8')
    return out


if __name__ == '__main__':
    if sys.argv[1:] == ['--specs']:
        print('\n'.join(specs()))
        sys.exit(0)
    sys.exit(K.main(sys.argv[1:]))
