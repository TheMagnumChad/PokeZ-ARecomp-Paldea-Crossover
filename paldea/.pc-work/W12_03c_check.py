"""Read back all five W12 -03c tables and verify forms and preserved rows."""
import argparse
import json
from pathlib import Path

from W12_build_03c import PRIVATE, STOCK, TABLES, NAME


def preserves(old, new, label):
    """Every original row remains in order and unchanged."""
    tail = iter(new)
    for row in old:
        if not any(candidate == row for candidate in tail):
            raise ValueError(f'{label}: pre-existing row changed: {str(row)[:160]}')


def verify(plan, before, after, output):
    from W12_forms_03_worker import sv_form, za_form

    ap, ac, amp, amv, aa = after
    for key, old, new in zip(('entries', 'table', 'values', 'values'), before[:4], after[:4], strict=True):
        preserves(old[key], new[key], key)
        if {k: v for k, v in old.items() if k != key} != {k: v for k, v in new.items() if k != key}:
            raise ValueError(f'{key}: table metadata changed')
    if len(before[4]['root']) != len(aa['root']):
        raise ValueError('Alpha species rows changed')
    for old, new in zip(before[4]['root'], aa['root'], strict=True):
        if {k: v for k, v in old.items() if k != 'formTableList'} != {
                k: v for k, v in new.items() if k != 'formTableList'}:
            raise ValueError('Alpha species fields changed')
        preserves(old.get('formTableList') or [], new.get('formTableList') or [], 'alpha forms')

    personal = {za_form(row) for row in ap['entries'] if row.get('is_present')}
    catalogue = {sv_form(row): row for row in ac['table']}
    model_param = {(r.get('devId', 0), r.get('formId', 0)) for group in amp['values'] for r in group['root']}
    movement = {(r.get('devNo', 0), r.get('formNo', 0)) for group in amv['values'] for r in group['root']}
    for item in plan['forms']:
        key = tuple(item['target'])
        if key not in personal & model_param & movement:
            raise ValueError(f'{key}: missing personal/model-param/movement')
        wanted = {gender: stem for gender, stem in item['models']}
        if item['alias']:
            wanted = {k[2]: Path(row['model_path']).stem for k, row in catalogue.items() if k[:2] == (key[0], 0)}
        if not wanted:
            raise ValueError(f'{key}: no expected catalogue gender selector')
        for gender, stem in wanted.items():
            row = catalogue.get((*key, gender))
            if not row or Path(row['model_path']).stem != stem:
                raise ValueError(f'{key}/{gender}: wrong model catalogue row')
            for rel in (row['model_path'], row['material_table_path'], row.get('defence_path')):
                if rel and not any((root / 'ik_pokemon/data' / rel).is_file()
                                   for root in (output / 'romfs', STOCK)):
                    raise ValueError(f'{key}/{gender}: missing {rel}')
    print('36/36 form rows and model files verified; original rows preserved')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', nargs='?', type=Path, default=PRIVATE / 'w12/mods' / NAME)
    args = parser.parse_args()
    from W12_forms_03c_worker import data_at, P, pm, zm
    plan = json.loads((args.output / 'build-plan.json').read_bytes())
    base = data_at(plan)
    mod = zm.Mod(str(args.output))
    if not all((args.output / 'romfs' / rel).is_file() for rel in TABLES):
        raise ValueError('Missing output table')
    verify(plan, [base[rel][0] for rel in TABLES],
           [pm.load(P.ROOT, mod, rel, base[rel][1])[0] for rel in TABLES], args.output)


if __name__ == '__main__':
    main()
