"""Stage the XK trainer fixture and derive its capture plan from XI."""
import json

from XI_overlay import TEMP, T, L, Schema, active_moves, encode, stage

LABEL = 'xk-battle-01'
FIVE = ((27, 1), (74, 1), (550, 1), (550, 2), (774, 1))


def main():
    assert not (T.PRIVATE / 'runs' / LABEL).exists()
    plan = json.loads((TEMP / 'xi-battle-02.json').read_bytes())
    spec = json.loads((TEMP / 'xi-battle-02-spec.json').read_bytes())
    table = T.ZA_TRDATA + '.bin'
    schema = Schema((T.ZA / (T.ZA_TRDATA + '.bfbs')).read_bytes())
    doc = schema.decode((T.PRIVATE / 'vp-overlays/vhn-g-c9ab56b10b/romfs' / table).read_bytes())
    dev_ids, move_names = L._enums(schema)
    symbols = {v: k for k, v in dev_ids.items()}
    supported = active_moves(move_names)
    personal = L.mounted_personal(
        (T.PRIVATE / 'w12/mods/w12-sv-pokemon-03-pw/romfs/avalon/data/personal_array.bin').read_bytes())
    row, = [r for r in doc['values'] if r['trid'] == 'pld_ek_nemona_t']
    for index, (dev, form) in enumerate(FIVE, 1):
        move = next(move_names[m] for m, *_ in personal[dev, form]['learnset']
                    if supported.get(move_names.get(m)))
        slot = dict(row['poke1'], devId=symbols[dev], formId=form, level=1)
        slot['waza1'] = dict(slot['waza1'], wazaId=move)
        for j in range(2, 5):
            slot[f'waza{j}'] = dict(slot[f'waza{j}'], wazaId=L.NULL_WAZA)
        row[f'poke{index}'] = slot
    raw = encode(schema, doc)
    observed, = [r for r in schema.decode(raw)['values'] if r['trid'] == row['trid']]
    assert [(dev_ids[p['devId']], p['formId']) for p in L._party(observed)] == list(FIVE)
    fixture_root = T.PRIVATE / LABEL
    fixture = fixture_root / (LABEL + '.json')
    if fixture.exists():
        assert (fixture_root / 'romfs' / table).read_bytes() == raw
    else:
        stage(fixture_root, {table: raw})

    plan.pop("render_at_1x", None)
    plan.update(label=LABEL,
                capture_frames=[8900] + list(range(12400, 17200, 300)) + [17190])
    plan_path = TEMP / f'{LABEL}.json'
    spec_path = TEMP / f'{LABEL}-spec.json'
    spec.update(label=LABEL, purpose='Capture five XK forms on the field in one trainer battle in send-out order.')
    spec['command'][-1] = plan_path.as_posix()
    extras = spec['env']['VH_EXTRA'].split(';')[:-1]
    xk = T.PRIVATE / 'w12-xk-forms-01/w12-xk-forms-01.json'
    vz = T.PRIVATE / 'w12-xk-locators-01/w12-xk-locators-01.json'
    spec['env']['VH_EXTRA'] = ';'.join([*extras, str(fixture), str(xk), str(vz)])
    plan_path.write_text(json.dumps(plan, indent=2) + '\n', encoding='utf-8')
    spec_path.write_text(json.dumps(spec, indent=2) + '\n', encoding='utf-8')
    (TEMP / 'xk-specs.txt').write_text(
        '# Requires XK overlay manifest and VZ locator manifest named in VH_EXTRA. Review f12400-f17190 for '
        'Alolan Sandshrew, Alolan Geodude, Blue-Striped Basculin, White-Striped Basculin and Minior form 1 '
        'in send-out order. See the modeled forms on the field, with lock-on or a visible HP change.\n'
        + spec_path.as_posix() + '\n', encoding='utf-8')
    print(spec_path)


if __name__ == '__main__':
    main()


