"""Offline, opt-in W12 trainer party restore. Outputs one private TrainerData overlay."""
import argparse
from copy import deepcopy
import hashlib
from collections import defaultdict
from pathlib import Path
import tempfile

import W6L_party_legal as legal
import W6S_trainer_shape as shape
import W12P_pack as packs
from W9_flat_write import encode

PRIVATE = legal.PRIVATE
TEMP = Path('D:/Games/Paldea/temp')
REL = Path(legal.TRDATA_REL)


def ledger():
    stages = defaultdict(dict)
    for line in Path(__file__).with_name('FR_w12_slots.md').read_text().splitlines():
        if not line.startswith('|paldea_'):
            continue
        trainer, slot, dev, form, level, labels = line.strip('|').split('|')
        for label in labels.split(', '):
            key = trainer, int(slot)
            stages[label].setdefault(key, set()).add((dev, int(form), int(level)))
    return stages


def coverage(revision):
    root = packs.mods_root() / revision / packs.PAYLOAD
    if any(not (root / f).is_file() for f in
           ('w12p.json', 'data.trpfd', 'data.trpfs.tail', 'members.bin')):
        return None
    return legal.w12p_packed(revision)


def party_file(stage):
    matches = [p for p in stage.rglob(REL.name) if p.is_relative_to(stage) and
               p.as_posix().endswith('/' + REL.as_posix())]
    if len(matches) != 1:
        raise ValueError(f'{stage}: expected one TrainerData, found {len(matches)}; specify a variant')
    return matches[0]


def sources(stage):
    path = (PRIVATE / stage).resolve()
    talk = next((s for s in ('-tf22', '-tf21', '-tf20') if s in path.as_posix()), None)
    if not path.is_relative_to(PRIVATE) or not talk:
        raise ValueError('select a private tf20 or tf21 stage')
    rel = path.relative_to(PRIVATE).as_posix()
    old = rel.replace('-r2' + talk, '-tf7').replace(talk, '-tf7')
    if rel.startswith('chatgpt/FR/'):
        label = rel.split('/')[2]
        old = old.replace('chatgpt/FR/', 'chatgpt/')
    elif rel.startswith(('chatgpt/ET/', 'chatgpt/HH/', 'chatgpt/HS/')):   # HH/HS are the ET combined gym shape
        label = 'ET'
        old = rel.replace('r1' + talk, 'r1').replace('/pg2/', '/pg/').replace('/effective2/', '/effective/')
    elif rel.startswith('w25/'):
        label = 'w25'
        old = old.replace('w25/fr/', 'w25/r2/')
    elif '/EC' in rel:
        label = 'EC-tf7'
    else:
        label = old.split('/')[0]
    return label, party_file(path), party_file(PRIVATE / old)


def identity(poke):
    return tuple(poke[k] for k in ('devId', 'formId', 'level'))


def restore(stage, out, stages, packed):
    from W6C_build import FIX17_TRIDS
    label, sealed, original = sources(stage)
    out = out.resolve()
    if out.drive.upper() != 'D:' or out.is_relative_to(PRIVATE) or out.exists():
        raise ValueError('choose a new D: directory outside the sealed private tree')
    schema = legal._schema()
    ids, moves = legal._enums(schema)
    value = schema.decode(sealed.read_bytes())
    rows = {r['trid']: r for r in value['values']}
    old = {r['trid']: r for r in schema.decode(original.read_bytes())['values']}
    by_trainer = defaultdict(dict)
    for (trainer, slot), species in stages[label].items():
        by_trainer[trainer][slot] = species
    template = rows[shape.TEMPLATE]['poke1']
    mounted = legal.mounted_personal()
    learn = {k: v['learnset'] or [] for k, v in mounted.items()}
    changed = {}
    expected = {}
    for trainer, slots in by_trainer.items():
        key = trainer if trainer in rows else FIX17_TRIDS.get(trainer, trainer)
        if key not in rows and trainer.startswith('paldea_w6t_') and len(trainer) > 27:
            key = 'paldea_w6t_' + hashlib.sha256(trainer.encode()).hexdigest()[:16]
        source = old.get(trainer, old.get(key))
        if key not in rows and source is None:
            continue  # release-wide ledger includes other variants
        if key not in rows or source is None:
            raise ValueError(f'unpaired trainer {trainer}')
        party = legal._party(source)
        missing = {i: identity(p) for i, p in enumerate(party, 1)
                   if not legal.has_stock_pack(ids[p['devId']], p['formId'])}
        if any(species not in slots.get(i, ()) for i, species in missing.items()):
            raise ValueError(f'original party disagrees with ledger: {trainer}')
        slots = missing
        if not slots:
            continue
        if packed is None or any((ids[d], f) not in packed for d, f, _ in slots.values()):
            raise ValueError(f'pack coverage incomplete: {trainer}')
        survivors = [identity(p) for i, p in enumerate(party, 1) if i not in slots]
        current = list(map(identity, legal._party(rows[key])))
        fallback = identity(next(r for r in rows.values() if r['trid'] == shape.TEMPLATE)['poke1'])
        tanpan = trainer == 'paldea_w6_area01_trainer_tanpan' and not survivors and current == [('DEV_ITOMARU', 0, party[0]['level'])]
        if not tanpan and current != (survivors or [(*fallback[:2], party[0]['level'])]):
            raise ValueError(f'unexpected sealed party: {trainer} {current=} {survivors=} {fallback=} {identity(party[0])=}')
        kept = iter(legal._party(rows[key]))
        for i, original_poke in enumerate(party, 1):
            if i not in slots:
                rows[key][f'poke{i}'] = next(kept)
                continue
            poke = deepcopy(template)
            poke.update({k: original_poke[k] for k in shape.KEEP_FIX18})
            dev, form, level = slots[i]
            allowed = legal.learnable(mounted, ids[dev], form) | legal.learnable(legal.stock_personal(), ids[dev], form)
            chosen = shape.level_moves(shape.species_learnset(learn, ids, poke), level, moves)
            if not chosen:
                chosen = sorted(allowed.intersection(moves) - {0})[:1]
            if not chosen:
                raise ValueError(f'no legal move for {trainer} slot {i}')
            for w in range(1, 5):
                poke[f'waza{w}'] = dict(wazaId=moves[chosen[w-1]] if w <= len(chosen) else legal.NULL_WAZA,
                                         isPlusWaza=False)
            rows[key][f'poke{i}'] = poke
        expected[key] = list(map(identity, party))
        changed[key] = slots
    if not changed:
        raise ValueError('no matching trainers')
    body = encode(schema, value)
    body, _ = legal.legalize_rows(body, changed, packed=packed)
    checked = schema.decode(body)['values']
    if any(list(map(identity, legal._party(r))) != expected[r['trid']]
           for r in checked if r['trid'] in expected):
        raise ValueError('restored party readback mismatch')
    bad = legal.violations({r['trid']: r for r in checked}, changed, dev_ids=ids, waza_names=moves,
                           mounted=legal.mounted_personal(), packed=packed)
    if bad:
        raise ValueError(str(bad[:1]))
    out.mkdir(parents=True, exist_ok=False)
    target = out / REL
    target.parent.mkdir(parents=True)
    target.write_bytes(body)
    if target.read_bytes() != body:
        raise IOError('output readback mismatch')
    return sum(map(len, changed.values()))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode', choices=('plan', 'apply'), default='plan', nargs='?')
    p.add_argument('--stage')
    p.add_argument('--out', type=Path)
    p.add_argument('--revision')
    p.add_argument('--selftest', action='store_true')
    a = p.parse_args()
    stages = ledger()
    revision = a.revision or next((p.name for p in sorted(packs.mods_root().glob('w12p-trainer-packs-*'), reverse=True) if (p / packs.PAYLOAD / 'w12p.json').is_file()), packs.FULL_REVISION)
    print('pack revision:', revision)
    packed = coverage(revision)
    if a.selftest:
        TEMP.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=TEMP) as tmp:
            for stage in ('w6t-03-t1-r2-tf20', 'w6t-03-t1-r2-tf21'):
                count = restore(stage, Path(tmp) / stage, stages, packed)
                print(f'selftest passed: {stage} {count} slots')
    elif a.mode == 'apply':
        if not a.stage or not a.out:
            p.error('apply requires --stage and --out')
        print('restored slots:', restore(a.stage, a.out, stages, packed))
    else:
        ids, _ = legal._enums(legal._schema())
        absent = set()
        for stage, slots in sorted(stages.items()):
            missing = [(d, f) for variants in slots.values() for d, f, _ in variants
                       if packed is None or (ids[d], f) not in packed]
            absent.update(missing)
            total = sum(map(len, slots.values()))
            print(f'{stage}: {total} ledger slot variants, {total - len(missing)} covered, {len(missing)} uncovered/unknown')
        print('unknown' if packed is None else 'missing', sorted(absent))


if __name__ == '__main__':
    main()







