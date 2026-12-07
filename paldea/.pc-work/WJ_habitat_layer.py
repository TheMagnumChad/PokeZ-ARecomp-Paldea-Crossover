"""WJ r10: habitat time lines on top of CT's sealed Compass habitat layer (post-process; CT's generator is untouched).

Input: CT's stage w17-sv-pokedex-03-violet-compass-projection-03-seal-01 (distribution rows + pokedex banks with
msg_ui_pokedex_sp_ct_<world>_<slot>_<form> place lines, 11 languages), Compass pokedata for Paldea / Kitakami /
Blueberry (Violet version rows, via the validated Compass layer), W12's remap, Z-A's own sentences
msg_ui_pokedex_time_01 ("Seen only during the day.") / _02 ("Seen only at night.") per language, and the
w17-dex-order bank (pokedex_30_06).
Rule: a species/form whose Compass rows (union of SV's timetable) exclude night gets time_01, night-only gets time_02,
on a second line (Z-A's own two-line habitat lines use "\\n", e.g. msg_ui_pokedex_sp_poke_447). Each line must fit
CT's 58-character cap; a language where it does not is listed with Z-A's shorter existing string, if one exists.
Output (unmounted): private/wj-habitat-time-01: romfs pokedex.{dat,tbl} x 11 (CT bank + time lines + pokedex_30_06),
CT's distribution table unchanged, data/<region>-habitat.json, manifest.json, report.json.
Usage: WJ_habitat_layer.py build | check
"""
from hashlib import sha256
import json
from pathlib import Path
import pickle
import re
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import W17_dex as w  # noqa: E402
from W17_msg import Msg, text, write_dat, write_tbl  # noqa: E402

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
CT = PRIVATE / 'chatgpt/CT/w17-sv-pokedex-03-violet-compass-projection-03-seal-01'
ORDER = PRIVATE / 'w17-dex-order-01/mods/w17-dex-order/romfs'
OUT = PRIVATE / 'wj-habitat-time-01'
TEMP = Path('D:/Games/Paldea/temp/wj')
BANK = 'ik_message/dat/{lang}/common/pokedex'
DIST = 'world/exl/pokedex_sp_distribution_data/pokedex_sp_distribution_data/pokedex_sp_distribution_data.bin'
POKEDATA = {'paldea': 'pokedata/pokedata_array', 'kitakami': 'pokedata_su1/pokedata_su1_array',
            'blueberry': 'pokedata_su2/pokedata_su2_array'}
WORLD = {'p1_wrld': 'paldea', 'p1_dlc1': 'kitakami', 'p1_dlc2': 'blueberry'}
TIMES = ('morning', 'noon', 'evening', 'night')
CAP = 58
LABEL = re.compile(r'msg_ui_pokedex_sp_ct_(p1_\w+?)_(\d{4})_(\d{3})')


def pokedata(region):
    cache = TEMP / f'compass-pokedata-{region}.pkl'
    if not cache.is_file():
        from sv_source import compass, read_layered
        from W9_flat import Schema
        p = 'world/data/encount/pokedata/' + POKEDATA[region]
        src = read_layered([p + '.bin', p + '.bfbs'], compass(), seconds=300, limit=1 << 30)
        cache.write_bytes(pickle.dumps(Schema(src[p + '.bfbs'][1]).decode(src[p + '.bin'][1], enum_names=False)['values']))
    return [r for r in pickle.loads(cache.read_bytes()) if r['versiontable']['B']]


def habitat(region):
    out = {}
    for r in pokedata(region):
        e = out.setdefault(f"{r['devid']}-{r['formno']}", {'areas': set(), 'levels': [99, 0], 'times': set()})
        e['areas'] |= {int(a) for a in str(r['area']).split(',') if a.strip()}
        e['levels'] = [min(e['levels'][0], r['minlevel']), max(e['levels'][1], r['maxlevel'])]
        e['times'] |= {t for t in TIMES if r['timetable'][t]}
    for e in out.values():
        on = [t for t in TIMES if t in e['times']]
        e['time'] = 'any' if len(on) == 4 else 'night' if on == ['night'] else 'day' if 'night' not in on else '+'.join(on)
        e['areas'], e['times'] = sorted(e['areas']), on
    return out


def bank(root, lang):
    rel = BANK.format(lang=lang)
    return Msg((root / f'{rel}.dat').read_bytes(), (root / f'{rel}.tbl').read_bytes())


def build_files():
    remap = {int(d): s for d, s in json.loads(w.REMAP.read_text(encoding='utf-8'))['map'].items()}
    dev_of = {s: d for d, s in remap.items()}
    hab = {r: habitat(r) for r in POKEDATA}
    files, report = {}, {'time_lines': {}, 'too_long': [], 'no_habitat_key': 0}
    for lang in w.ZA_LANGS:
        ct, za, order = bank(CT / 'romfs', lang), w.msg(w.ZA_FILES, 'ik_message', lang, 'pokedex')[0], bank(ORDER, lang)
        sentence = {'day': za.get('msg_ui_pokedex_time_01'), 'night': za.get('msg_ui_pokedex_time_02')}
        assert all(sentence.values()), lang
        labels, lines = list(ct.labels), list(ct.lines)
        count = 0
        for i, label in enumerate(labels):
            m = LABEL.fullmatch(label)
            if not m:
                continue
            region, slot, form = WORLD[m[1]], int(m[2]), int(m[3])
            e = hab[region].get(f'{dev_of.get(slot, slot)}-{form}')
            if e is None:
                report['no_habitat_key'] += lang == 'English'
                continue
            if e['time'] not in sentence:
                continue
            place, extra = lines[i][0], sentence[e['time']][0]
            place, extra = place[:place.index(0)] if 0 in place else place, extra[:extra.index(0)] if 0 in extra else extra
            for part in (text(place + (0,)), text(extra + (0,))):
                if len(part) > CAP:
                    report['too_long'].append([lang, label, part])
            lines[i] = (place + (0x0a,) + extra + (0,), lines[i][1])
            count += 1
        for label in order.labels:                     # union with w17-dex-order: the National title line
            if label not in ct.index:
                labels.append(label)
                lines.append(order.get(label))
        files[BANK.format(lang=lang) + '.dat'] = write_dat(lines)
        files[BANK.format(lang=lang) + '.tbl'] = write_tbl(labels + [ct.max_label])
        back = Msg(files[BANK.format(lang=lang) + '.dat'], files[BANK.format(lang=lang) + '.tbl'])
        assert back.labels == labels and back.lines == lines, lang
        report['time_lines'][lang] = count
    files[DIST] = (CT / 'romfs' / DIST).read_bytes()
    for region, rows in hab.items():
        files[f'data/{region}-habitat.json'] = json.dumps(rows, indent=1).encode('utf-8')
    report['habitat_keys'] = {r: len(v) for r, v in hab.items()}
    report['time_split'] = {r: {t: sum(e['time'] == t for e in v.values()) for t in ('any', 'day', 'night')}
                            for r, v in hab.items()}
    return files, report


def build():
    files, report = build_files()
    if OUT.exists():
        shutil.rmtree(OUT)
    for rel, body in files.items():
        dest = OUT / (rel if rel.startswith('data/') else f'romfs/{rel}')
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(body)
    manifest = {'layer': 'wj-habitat-time-01', 'mounted': False, 'base': CT.name,
                'files': {(r if r.startswith('data/') else f'romfs/{r}'): sha256(b).hexdigest() for r, b in sorted(files.items())}}
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=1), encoding='utf-8')
    (OUT / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    return report


def check():
    manifest = json.loads((OUT / 'manifest.json').read_text(encoding='utf-8'))
    for rel, digest in manifest['files'].items():
        assert sha256((OUT / rel).read_bytes()).hexdigest() == digest, rel
    files, report = build_files()                 # inputs still give the same bytes
    assert all(sha256(b).hexdigest() == manifest['files'][r if r.startswith('data/') else f'romfs/{r}'] for r, b in files.items())
    return {'ok': True, 'files': len(manifest['files']), 'time_lines': report['time_lines']['English'],
            'too_long': len(report['too_long'])}


if __name__ == '__main__':
    if (sys.argv[1] if len(sys.argv) > 1 else 'check') == 'build':
        r = build()
        print(json.dumps({k: r[k] for k in ('time_lines', 'no_habitat_key', 'habitat_keys', 'time_split')}, ensure_ascii=False))
        print(json.dumps(r['too_long'][:8], ensure_ascii=False))
    print(json.dumps(check()))
