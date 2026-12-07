"""MZ: p1_ekhm load-hang bisect round after lc-ek5-bs5c hung (JN_house_hang.md "MZ bisect").

Each plan/spec is lc-ek5-bs5c (same boot, input, save, stop 9000, captures, za-mh-17 + fo-open-trace) with JN_HOUSE=<mz mode> (JN_house_run.MZ_PLACEMENT).
Output: D:/Games/Paldea/temp/kw/<label>.json + <label>-spec.json; run order in D:/Games/Paldea/temp/mz-new-specs.txt. Static; specs run in the lead slot."""
import json
from pathlib import Path

TEMP = Path('D:/Games/Paldea/temp')
OUT = TEMP / 'kw'
RUNS = Path('D:/Games/Paldea/pc-agent-20261114/private/runs')
BASE = OUT / 'lc-ek5-bs5c'
# run order: (mode, label, what)
ROUNDS = (
    ('mz-empty', 'mz-ek5-empty', 'placement table with ALL rows removed (0 rows, all 47 groups kept); transform/asset tables + container as bs5c'),
    ('mz-cont', 'mz-ek5-cont', 'house container link + leaf ONLY; placement, transform and asset tables all stock (no ek5 table at all)'),
    ('mz-stock', 'mz-ek5-stock', 'placement table = decoded + re-encoded STOCK rows only (no Mom rows); transform/asset tables + container as bs5c'),
    ('mz-momup', 'mz-ek5-momup', 'stock placement rows + ONLY npc_pld_ek_mom_up (bs5c half A); transform/asset tables + container as bs5c'),
    ('mz-momdn', 'mz-ek5-momdn', 'stock placement rows + ONLY npc_pld_ek_mom (bs5c half B); transform/asset tables + container as bs5c'),
    ('mz-nt', 'mz-ek5-nt', 'bs5c placement table (stock + both Mom rows) but transform + asset tables back to stock; container as bs5c'),
    ('mz-g1', 'mz-ek5-g1', 'ONLY if mz-stock hangs: re-encoded stock placement, rows of groups 0-10 only (other groups emptied)'),
    ('mz-g2', 'mz-ek5-g2', 'ONLY if mz-stock hangs: re-encoded stock placement, rows of groups 11-22 only'),
    ('mz-g3', 'mz-ek5-g3', 'ONLY if mz-stock hangs: re-encoded stock placement, rows of groups 23-34 only'),
    ('mz-g4', 'mz-ek5-g4', 'ONLY if mz-stock hangs: re-encoded stock placement, rows of groups 35-46 only'),
)


def main():
    plan0 = json.loads(Path(f'{BASE}.json').read_bytes())
    spec0 = json.loads(Path(f'{BASE}-spec.json').read_bytes())
    listed = []
    for mode, label, what in ROUNDS:
        if (RUNS / label).exists():
            raise FileExistsError(label)
        plan_path = (OUT / f'{label}.json').as_posix()
        spec = dict(spec0, label=label)
        spec['purpose'] = (f'MZ ({mode}) p1_ekhm load-hang bisect on lc-ek5-bs5c (hangs): {what}. Same boot/input/save as bs5c up to the house '
                           'jump (A f3010), stop 9000, za-mh-17 with only LARECOMP_FO_OPEN_TRACE=1. Bedroom renders at f8900 = safe; '
                           'loading tip = hangs (JN_house_hang.md "MZ bisect" readout guide).')
        spec['command'] = spec0['command'][:-1] + [plan_path]
        spec['env'] = dict(spec0['env'], JN_HOUSE=mode)
        (OUT / f'{label}.json').write_text(json.dumps(dict(plan0, label=label), indent=2), encoding='utf-8')
        spec_path = OUT / f'{label}-spec.json'
        spec_path.write_text(json.dumps(spec, indent=2), encoding='utf-8')
        listed.append(spec_path.as_posix())
        print(label)
    (TEMP / 'mz-new-specs.txt').write_text('\n'.join(listed) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
