"""NQ: p1_ekhm load-hang round after mz-ek5-momup and mz-ek5-momdn both hung (JN_house_hang.md "NQ").

Each plan/spec is mz-ek5-momdn (same boot, input, save, stop 9000, captures, za-mh-17 + fo-open-trace) with
JN_HOUSE=<nq mode> (JN_house_run.NQ_MODES): mz-momdn plus exactly ONE change.
Output: D:/Games/Paldea/temp/kw/<label>.json + <label>-spec.json; run order in D:/Games/Paldea/temp/nq-new-specs.txt.
Static; specs run in the lead slot."""
import json
from pathlib import Path

TEMP = Path('D:/Games/Paldea/temp')
OUT = TEMP / 'kw'
RUNS = Path('D:/Games/Paldea/pc-agent-20261114/private/runs')
BASE = OUT / 'mz-ek5-momdn'
# run order: (mode, label, what)
ROUNDS = (
    ('nq-tfo', 'nq-ek5-tfo', "transform table = STOCK + only Mom's row (same 9 t1 Driver groups as ek5); asset table is byte-identical to stock anyway"),
    ('nq-dot', 'nq-ek5-dot', "Mom row createScenePath 't1_place_npc_object' -> './' (the value every stock t1_i001 interior spawner uses)"),
    ('nq-tfr', 'nq-ek5-tfr', "transform = STOCK + Mom's row in the stock t1_i001 room groups 17-19 instead of the 9 t1 Driver groups"),
    ('nq-nav', 'nq-ek5-nav', 'house root also links the stock t1_i001 resident (navmesh) + imap sub-scenes'),
)


def main():
    plan0 = json.loads(Path(f'{BASE}.json').read_bytes())
    spec0 = json.loads(Path(f'{BASE}-spec.json').read_bytes())
    if spec0['env'].get('JN_HOUSE') != 'mz-momdn':
        raise ValueError('base spec is not mz-momdn')
    listed = []
    for mode, label, what in ROUNDS:
        if (RUNS / label).exists():
            raise FileExistsError(label)
        plan_path = (OUT / f'{label}.json').as_posix()
        spec = dict(spec0, label=label)
        spec['purpose'] = (f'NQ ({mode}) p1_ekhm load-hang bisect on mz-ek5-momdn (hangs): {what}; everything else as momdn. '
                           'Same boot/input/save, house jump A f3010, stop 9000, za-mh-17 with only LARECOMP_FO_OPEN_TRACE=1. '
                           'Bedroom renders at f8900 = safe; loading tip = hangs (JN_house_hang.md "NQ" readout guide).')
        spec['command'] = spec0['command'][:-1] + [plan_path]
        spec['env'] = dict(spec0['env'], JN_HOUSE=mode)
        (OUT / f'{label}.json').write_text(json.dumps(dict(plan0, label=label), indent=2), encoding='utf-8')
        spec_path = OUT / f'{label}-spec.json'
        spec_path.write_text(json.dumps(spec, indent=2), encoding='utf-8')
        listed.append(spec_path.as_posix())
        print(label)
    (TEMP / 'nq-new-specs.txt').write_text('\n'.join(listed) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
