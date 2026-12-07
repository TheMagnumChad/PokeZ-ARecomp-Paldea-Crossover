"""Fill the one portable form whose W12 PW personal row is absent."""
import json

from XK_forms import BASE, OUT, P, WORK, pm, zm
from W12_forms_03_worker import SVP, insert_forms, za_form


def main():
    key = (901, 1)
    work = WORK / 'personal'
    work.mkdir(parents=True, exist_ok=True)
    personal, schema = pm.load(P.ROOT, zm.Mod(str(BASE)), pm.PERSONAL)
    donor, = (r for r in SVP.decode_sv(work=work, schema_output=work) if za_form(r) == key)
    template, = (r for r in personal['entries'] if za_form(r) == (901, 0) and r.get('is_present'))
    remap = json.loads((P.BASE / 'species-remap-01.json').read_bytes())['map']
    usable, _ = pm.usable_moves(P.ROOT)
    row = SVP.convert(donor, template, usable, {int(k): v for k, v in remap.items()})
    row['species'].update(species_index=901, species_form=1, f2=901)
    for field in ('f2', 'f17'):
        if field in template:
            row[field] = template[field]
    personal['entries'] = insert_forms([r for r in personal['entries'] if za_form(r) != key], za_form, [row])
    output = zm.Mod(str(OUT))
    pm.save(output, pm.PERSONAL, personal, schema)
    actual = pm.load(P.ROOT, output, pm.PERSONAL)[0]
    assert sum(za_form(r) == key and bool(r.get('is_present')) for r in actual['entries']) == 1
    print('901/1 personal row round-trips')


if __name__ == '__main__':
    main()
