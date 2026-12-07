"""XU: twin of the teaser spec vhn-91fy with xu-nemona-ball-01 appended to VH_EXTRA (static; not queued).
    XU_ball_spec.py [LABEL]   (default vhn-91fy-xub1) -> D:/Games/Paldea/temp/xu/proof/LABEL.json + LABEL-spec.json
"""
import json, sys
from pathlib import Path

VH = Path('D:/Games/Paldea/temp/vh')
OUT = Path('D:/Games/Paldea/temp/xu/proof')
LAYER = 'D:/Games/Paldea/pc-agent-20261114/private/xu-nemona-ball-01/xu-nemona-ball-01.json'


def main(label):
    spec = json.loads((VH / 'vhn-91fy-spec.json').read_text(encoding='utf-8'))
    src = Path(spec['command'][-1])
    control = json.loads(src.read_text(encoding='utf-8'))
    cp, sp = OUT / f'{label}.json', OUT / f'{label}-spec.json'
    for p in (cp, sp):
        if p.exists():
            raise SystemExit(f'{p} exists: choose a new label')
    control['label'] = label
    spec['label'] = label
    spec['command'] = spec['command'][:-1] + [cp.as_posix()]
    spec['env'] = dict(spec['env'], VH_EXTRA=spec['env']['VH_EXTRA'] + ';' + LAYER)
    spec['purpose'] = ('XU twin of vhn-91fy + xu-nemona-ball-01 (Nemona tr4003 ball clips: right_attach keyed to Z-A\'s '
                       'hold pose, mapped through her hand anatomy). READ f12430-12490: the ball in her hand shows the '
                       'red top toward her throw direction / camera as Z-A trainers do, not the plain white half. '
                       'Everything else as vhn-91fy.')
    OUT.mkdir(parents=True, exist_ok=True)
    cp.write_text(json.dumps(control, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    sp.write_text(json.dumps(spec, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(sp.as_posix())


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'vhn-91fy-xub1')
