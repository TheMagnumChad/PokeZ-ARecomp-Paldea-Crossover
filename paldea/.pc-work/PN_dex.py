"""Audit W17/W12 and stage the private, data-only PN Pokédex variant."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import tempfile
from unittest.mock import patch

import GO_dex_audit as audit
import W17_dex as dex
import W17_mount as native
from W17_msg import write_dat, write_tbl
from sv_source import compass

MOD = 'w17-sv-pokedex-pn-01'
STAGE = dex.W17 / 'overlay-pn-01'
PLAN = STAGE / 'dex-plan.json'
ROMFS = STAGE / 'mods' / MOD / 'romfs'
TEMP = Path('D:/Games/Paldea/temp')
W12 = audit.W12_02 / 'romfs'
TARGETS = ((225, 1), (881, 0), (882, 0), (883, 0), (330, 1), (235, 1), (143, 1))
SAMPLE = tuple((slot, 0) for slot in range(906, 916))  # Paldea Nos. 1–10
QA_SLOTS = (906, 881, 882, 883)
CUSTOM_NUMBERS = {881: 401, 882: 402, 883: 403}

DELIBIRD_TEXT = {
    'English': ('Mega Delibird', 'Its bag swells with Mega Evolution energy. It hurls presents from the bag.'),
    'French': ('Méga-Cadoizo', 'Son sac se gonfle sous l’effet de la Méga-Évolution. Il en tire des cadeaux qu’il lance.'),
    'German': ('Mega-Botogel', 'Sein Beutel schwillt durch die Energie der Mega-Entwicklung an. Es schleudert Geschenke daraus.'),
    'Italian': ('MegaDelibird', 'Il suo sacco si gonfia con l’energia della megaevoluzione. Da lì estrae regali da scagliare.'),
    'JPN': ('メガデリバード', 'メガシンカの エネルギーで ふくろが ふくらむ。 なかから プレゼントを なげつける。'),
    'JPN_KANJI': ('メガデリバード', 'メガシンカの エネルギーで 袋が 膨らむ。 中から プレゼントを 投げつける。'),
    'Korean': ('메가딜리버드', '메가진화의 에너지로 자루가 부풀어 오른다. 자루에서 선물을 꺼내 던진다.'),
    'LATAM': ('Mega-Delibird', 'Su saco se hincha con la energía de la megaevolución. Saca regalos del saco y los lanza.'),
    'Simp_Chinese': ('超级信使鸟', '袋子因超级进化的能量而膨胀。它从袋中取出礼物扔出去。'),
    'Spanish': ('Mega-Delibird', 'Su saco se hincha con la energía de la megaevolución. De él saca regalos que arroja.'),
    'Trad_Chinese': ('超級信使鳥', '袋子因超級進化的能量而膨脹。牠從袋中取出禮物扔出去。'),
}


def digest(body):
    return sha256(body).hexdigest()


def icon_paths(catalogue, key):
    return sorted({p.removeprefix('romfs/') for r in catalogue[key]
                   for p in audit.ar.paths(r['f1'], r['f6'])})


def stage(parent, plan, personal, catalogue, profile):
    from run_w18_custom_lead_qa import DELIBIRD

    if STAGE.exists():
        raise FileExistsError(STAGE)
    for s in plan['species']:
        if s['slot'] in CUSTOM_NUMBERS and s.get('custom'):
            s['paldea'] = CUSTOM_NUMBERS[s['slot']]
            s['numbered_forms']['paldea'] = [0]
    if personal[225, 1]['height'] != personal[225, 0]['height'] or personal[225, 1]['weight'] != personal[225, 0]['weight']:
        raise ValueError('Mega Delibird dimensions differ from the base form')
    with tempfile.TemporaryDirectory(dir=STAGE.parent, prefix='pn-stage-') as temp:
        work = Path(temp) / STAGE.name
        work.mkdir()
        files = {}
        for row in parent['files']:
            logical = row['logical_path']
            files[logical] = (dex.OVERLAY / row['relative_file']).read_bytes()
        for lang, (form, description) in DELIBIRD_TEXT.items():
            folder = f'ik_message/dat/{lang}/common'
            for name, value in (('zkn_form', form), ('zukan_comment_A', description),
                                ('zkn_height', None), ('zkn_weight', None)):
                logical = f'{folder}/{name}'
                prefix = dex.FILES[name][2]
                msg = audit.Msg(files[logical + '.dat'], files[logical + '.tbl'])
                base = msg.get(prefix + '225_000')
                line = base if value is None else (dex._units(value), base[1])
                dex.place(msg.lines, msg.labels, msg.index, dex.stripped_identity(msg), prefix + '225_001', line)
                files[logical + '.dat'] = write_dat(msg.lines)
                files[logical + '.tbl'] = write_tbl(msg.labels_with_max())
        portraits = {logical: (DELIBIRD / logical).read_bytes() for logical in icon_paths(catalogue, (225, 1))}
        plan_body = json.dumps(plan, ensure_ascii=False, indent=1).encode()
        def write(inputs):
            rows = []
            for logical, body in sorted(inputs.items()):
                rel = Path('mods') / MOD / 'romfs' / logical
                dest = work / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(body)
                rows.append(dict(logical_path=logical, relative_file=rel.as_posix(), size=len(body), sha256=digest(body)))
            return rows

        (work / PLAN.name).write_bytes(plan_body)
        manifest = dict(parent, mod=MOD, files=write(files), portraits=write(portraits),
                        plan_sha256=digest(plan_body), compass=profile,
                        parent_sha256=digest((dex.OVERLAY / 'overlay-manifest.json').read_bytes()))
        (work / 'overlay-manifest.json').write_text(json.dumps(manifest, indent=1), encoding='utf-8')
        verify(work)
        work.rename(STAGE)


def selected_overlay(path=STAGE):
    return patch.multiple(native, OVERLAY=path, PLAN=path / PLAN.name, MOD=MOD)


def verify(path=STAGE):
    with selected_overlay(path), patch.object(dex, 'MOD_ROOT', path / ROMFS.relative_to(STAGE)):
        manifest, plan = native.verify()
    for row in manifest['portraits']:
        body = (path / row['relative_file']).read_bytes()
        if len(body) != row['size'] or digest(body) != row['sha256']:
            raise ValueError(f'Changed portrait: {row["logical_path"]}')
    return manifest, plan


def coverage(banks, mons, slot, form, field):
    if field == 'name':
        return slot < len(mons.lines) and not dex.placeholder(mons.lines[slot][0])
    prefix = dex.FILES[field][2]
    bank = banks[field]
    label = f'{prefix}{slot:03d}'
    if field != 'zkn_type':
        label += f'_{form:03d}'
    # An explicit empty base-form label is normal for species without a form name.
    return bank.get(label) is not None if field == 'zkn_form' and form == 0 else audit.has(bank, label)


def audit_rows(folder, plan, personal, catalogue):
    by_slot = {s['slot']: s for s in plan['species']}
    by_dev = {s['dev']: s for s in plan['species']}
    present = {slot for (slot, form), row in personal.items() if form == 0 and row['present']}
    appended = [by_dev[dev]['slot'] for dev in plan['append_order_devs'] if by_dev[dev]['slot'] in present]
    numbers = {slot: i for i, slot in enumerate(appended, 365)}
    ar_hashes = {r['relative_file'].removeprefix('romfs/'): r['sha256']
                 for r in json.loads((audit.ar.STAGE / audit.ar.MANIFEST).read_bytes())['files']}
    fields = ('name', 'zkn_type', 'zukan_comment_A', 'zkn_height', 'zkn_weight', 'zkn_form')
    missing = {k: {f: [] for f in fields} for k in TARGETS + SAMPLE}
    for lang in dex.ZA_LANGS:
        path = W12 / f'ik_message/dat/{lang}/common/monsname.dat'
        names = audit.Msg(path.read_bytes(), None)
        common = folder / 'ik_message/dat' / lang / 'common'
        banks = {field: audit.bank(common, field) for field in fields if field != 'name'}
        for key, gaps in missing.items():
            for field in fields:
                if not coverage(banks, names, *key, field):
                    gaps[field].append(lang)
    for key, gaps in missing.items():
        slot, form = key
        row = personal[key]
        s = by_slot[slot]
        regions = ','.join(f'{r}:{s[r]}' for r, *_ in dex.REGIONS if r in s)
        paths = icon_paths(catalogue, key)
        owners = []
        for rel in paths:
            for owner, source in (('PN', folder), ('W12', W12), ('GE', audit.DELTA / 'romfs'), ('ZA', dex.ZA_FILES)):
                if (source / rel).is_file():
                    owners.append('AR' if digest((source / rel).read_bytes()) == ar_hashes.get(rel) else owner)
                    break
            else:
                owners.append('missing')
        note = []
        if slot in CUSTOM_NUMBERS and not regions:
            note.append('no regional row')
        if slot in CUSTOM_NUMBERS:
            note.append('English fallback for W18 name, category and description')
        elif key in TARGETS[4:]:
            note.append('English fallback for W18 form name and description')
        if form and form not in {f for fs in s['numbered_forms'].values() for f in fs}:
            note.append('regional row is species-level; verify form picker natively')
        yield [slot, form, s['name'], row['slots'][2], numbers.get(slot, row['slots'][2]), regions or '-',
               row['height'], row['weight'], 'present' if row['present'] else 'missing',
               *[','.join(gaps[f]) or '11/11' for f in fields], ','.join(owners), '; '.join(note)]


def main():
    parent, plan = native.verify()
    personal = dex.personal(W12 / native.PERSONAL)
    catalogue = audit.catalogue((W12 / audit.CATALOG).read_bytes())
    layer = compass(dex.SV_SOURCE)
    relevant = [p for p in sorted(layer.members()) if 'personal_array' in p or
                any(tag in p for tag in ('/monsname.', '/zkn_', '/zukan_comment_'))]
    if relevant:
        raise ValueError(f'Compass has dex overrides that require review: {relevant}')
    baseline = list(audit_rows(dex.MOD_ROOT, plan, personal, catalogue))
    if not STAGE.exists():
        stage(parent, plan, personal, catalogue, layer.identity())
    _, variant = verify()
    fixed = list(audit_rows(ROMFS, variant, personal, catalogue))
    with (TEMP / 'pn-dex-audit.tsv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream, delimiter='\t')
        writer.writerow(['overlay', 'slot', 'form', 'species', 'w12_slot_2', 'w17_slot_2', 'regional_numbers',
                         'height_cm', 'weight_hg', 'personal_form', 'name_missing', 'category_missing',
                         'description_missing', 'height_missing', 'weight_missing', 'form_text_missing',
                         'portrait_sources', 'notes'])
        writer.writerows([label, *r] for label, rows in [('baseline', baseline), ('PN', fixed)] for r in rows)
    print(f'{len(fixed)} audited targets, {STAGE}, Compass has no applicable personal or dex-bank overrides')


if __name__ == '__main__':
    main()
