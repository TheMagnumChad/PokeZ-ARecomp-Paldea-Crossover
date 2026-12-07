"""XD7: titan-scale-02 = Titan-only forms, so no other boss shares the Titans' size (replaces titan-scale-01).

What picks the cfg: the encount row's (devNo, formNo) -> poke_resource_table row -> model_path; the executable
appends its rodata suffixes `_bousou` / `_oybn` / `_base` (main.rodata 0xb7a67 / 0x10fe28 / 0x14656b) to the model
stem. Raids (CV_raids) and Rogue bosses resolve the same (dev, 0) row, so they share `<stem>_bousou` today.
Fix (the W18 Mega-form pattern, W18_mega.delibird_rows): per Titan species a new form N = next free form, rows
cloned from form 0 in personal (f8 = 8, the battle-only flag every Mega form carries), catalog, model_param,
movement_param; the catalog row's model_path/config_path point at stem `<model>_titan` IN THE SAME FOLDER (the
trmdl references its meshes/skeleton/material by bare filename, so a byte copy resolves the same files); every
`<model>_base*` file is copied under that stem too (whether the engine builds `_base` from the model stem or the
cfg stem, it finds them). Animations, skeleton, material, icon, hit body (defence_path) stay the form-0 paths.
Encount: only the 11 Titan rows change: formNo N, oyabunProbability 0, talentScale 0 (phase 1) / 255 (phase 2).
Stock `<model>_bousou` (and W9's copies) are untouched, so raid/Rogue bosses keep their size.
Size: Titan cfg = served plain cfg with slots 1/2 (min/max draw scale) = M1 x mid(base), M2 x max(base); the base is
read at build time, so a rebuild after XR's height-accuracy base composes (Titan = multiplier on the normal individual).
Slots 3-8 (close-up camera block) are NOT scaled: every stock Rogue Mega `_bousou` cfg is its plain cfg with only
slots 1/2 raised (2.0-2.5x) and these slots identical (Pikachu 3.81 > Absol 2.4 => body-relative units).
Tables are whole files over W12/W18/XK: VX must order this layer after every writer of them; re-run on their change.
usage: XD7_titan_form.py dry | stage      (codex python; reads stock files through W9_archive)
"""
import json
import struct
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import W12_env  # noqa: E402

zm, pm = W12_env.toolkit()
from W9_archive import Game  # noqa: E402

OUT = Path('D:/Games/Paldea/pc-agent-20261114/private/xd/titan-scale-02')
SB = Path('D:/Games/Paldea/shared-build')
ZA_ROOT = 'D:/Games/Paldea/pc-agent-20261114/private/w12/za-root'
DATA = 'ik_pokemon/data/'
ENCOUNT = 'world/ik_data/field/pokemon/encount_data/encount_data/encount_data_array.bin'
# dev slot -> (model folder, encount stem, M1 phase-1 multiplier, M2 phase-2 multiplier, SV source)
TITANS = {962: ('pm1066/pm1066_00_00', 'titan_klawf', 5.0, 5.0),
          959: ('pm1063/pm1063_00_00', 'titan_bombirdier', 5.0, 5.0),
          944: ('pm1048/pm1048_00_00', 'titan_orthworm', 5.0, 8.0),
          986: ('pm1090/pm1090_00_00', 'titan_iron_treads', 8.0, 8.0),
          931: ('pm1035/pm1035_00_00', 'titan_dondozo', 2.5, 2.5),
          952: ('pm1056/pm1056_11_00', 'titan_tatsugiri', 2.0, 2.0)}
BASE_SUFFIXES = ['_base.tracl', '_base.tracn', '_base.tracp', '_base.tracr', '_base.tracs', '_base.tralk',
                 '_base.trmdt', '_base.trslp', '_base_motion_detector.trmdd']


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def roots():
    cur = json.loads((SB / 'cand-current.json').read_text(encoding='utf-8'))
    base = [Path(cur['mods'][m]) / 'romfs' for m in reversed(list(cur['mods'])) if m != 'candidates']  # later wins
    return [Path(cur['mods']['candidates']) / 'romfs'] + base         # served first-wins order


class Served:
    """pm-compatible mod: path_for = the served copy (candidate group, then base mods); stock via za-root/Game."""

    def __init__(self):
        self.roots, self.game, self.used = roots(), None, {}

    def path_for(self, rel):
        for r in self.roots:
            if (r / rel).is_file():
                self.used[rel] = r.parent.name
                return str(r / rel)
        return str(self.roots[0] / rel)

    def read(self, rel):
        p = Path(self.path_for(rel))
        if p.is_file():
            return p.read_bytes()
        if self.game is None:
            self.game = Game('za').__enter__()
        own = self.game.owners([rel])[rel]
        if not own:
            return None
        self.used[rel] = 'za-stock'
        return self.game.read(rel, own[0])


def slot_addr(d, slot):
    t = struct.unpack_from('<I', d, 0)[0]
    vt = t - struct.unpack_from('<i', d, t)[0]
    o = struct.unpack_from('<H', d, vt + 4 + 2 * slot)[0] if 4 + 2 * slot < struct.unpack_from('<H', d, vt)[0] else 0
    return t + o if o else None


def titan_cfg(plain, m1, m2):
    d = bytearray(plain)
    a1, a2 = slot_addr(d, 1), slot_addr(d, 2)
    require(a1 and a2, 'cfg has no scale slots 1/2')
    lo, hi = struct.unpack_from('<f', d, a1)[0], struct.unpack_from('<f', d, a2)[0]
    require(0.05 < lo <= hi < 20, f'odd scale range {lo} {hi}')
    new = (m1 * (lo + hi) / 2, m2 * hi)
    struct.pack_into('<f', d, a1, new[0])
    struct.pack_into('<f', d, a2, new[1])
    require(sum(x != y for x, y in zip(d, plain)) <= 8, 'cfg edit touched more than slots 1/2')
    return bytes(d), {'base': [round(lo, 4), round(hi, 4)], 'titan': [round(v, 4) for v in new]}


def key(e):
    s = e['species_info']
    return s.get('species', 0), s.get('form', 0), s.get('gender', 0)


def build():
    mod = Served()
    files, report = {}, {'titans': {}}
    per, per_s = pm.load(ZA_ROOT, mod, pm.PERSONAL)
    cat, cat_s = pm.load(ZA_ROOT, mod, pm.CATALOG)
    mp, mp_s = pm.load(ZA_ROOT, mod, pm.MODEL_PARAM)
    mv, mv_s = pm.load(ZA_ROOT, mod, pm.MOVE_PARAM)
    pid = lambda r: (r['species']['species_index'], r['species'].get('species_form', 0))  # noqa: E731
    forms = {}
    for dev, (folder, stem, m1, m2) in TITANS.items():
        model = folder.split('/')[1]
        used = {f for d, f in map(pid, per['entries']) if d == dev} | {k[1] for k in map(key, cat['table']) if k[0] == dev}
        n = max(used) + 1
        forms[dev] = n
        # personal: clone form 0 as battle-only form n (f8 = 8 as on every Mega form row)
        i0 = max(i for i, r in enumerate(per['entries']) if pid(r)[0] == dev)
        row = json.loads(json.dumps(next(r for r in per['entries'] if pid(r) == (dev, 0))))
        row['species']['species_form'], row['species']['f8'] = n, 8
        per['entries'].insert(i0 + 1, row)
        # catalog: form-0 row, model/config -> _titan stem in the same folder
        e0 = next(e for e in cat['table'] if key(e) == (dev, 0, 0))
        e = json.loads(json.dumps(e0))
        e['species_info']['form'] = n
        require(e['model_path'] == f'{folder}/{model}.trmdl' and e['config_path'] == f'{folder}/{model}.trpokecfg',
                f'unexpected catalog paths for {dev}: {e["model_path"]}')
        e['model_path'], e['config_path'] = f'{folder}/{model}_titan.trmdl', f'{folder}/{model}_titan.trpokecfg'
        cat['table'].insert(cat['table'].index(e0) + 1, e)
        # model_param / movement_param: form-0 group cloned as form n
        for doc, k, fk in ((mp, 'devId', 'formId'), (mv, 'devNo', 'formNo')):
            g0 = [i for i, g in enumerate(doc['values']) if g['root'][0].get(k) == dev and not g['root'][0].get(fk)]
            require(len(g0) == 1, f'{k} {dev}: {len(g0)} form-0 groups')
            g = json.loads(json.dumps(doc['values'][g0[0]]))
            for r in g['root']:
                r[fk] = n
            doc['values'].insert(g0[0] + 1, g)
        # files under the _titan stem
        plain = mod.read(f'{DATA}{folder}/{model}.trpokecfg')
        trmdl = mod.read(f'{DATA}{folder}/{model}.trmdl')
        require(plain and trmdl, f'no served plain cfg/trmdl for {folder}')
        cfg, size = titan_cfg(plain, m1, m2)
        files[f'{DATA}{folder}/{model}_titan.trmdl'] = trmdl
        files[f'{DATA}{folder}/{model}_titan.trpokecfg'] = cfg
        files[f'{DATA}{folder}/{model}_titan_bousou.trpokecfg'] = cfg
        base = []
        for suf in BASE_SUFFIXES:
            body = mod.read(f'{DATA}{folder}/{model}{suf}')
            if body:
                files[f'{DATA}{folder}/{model}_titan{suf}'] = body
                base.append(suf)
        report['titans'][stem] = dict(dev=dev, form=n, multipliers=[m1, m2], cfg=size, base_copied=base,
                                      plain_from=mod.used.get(f'{DATA}{folder}/{model}.trpokecfg'))
    out = {}
    for rel, doc, s in ((pm.PERSONAL, per, per_s), (pm.CATALOG, cat, cat_s), (pm.MODEL_PARAM, mp, mp_s),
                        (pm.MOVE_PARAM, mv, mv_s)):
        tmp = OUT.parent / 'titan-scale-02-tmp'

        class T:
            def path_for(self, r, tmp=tmp):
                return str(tmp / r)
        pm.save(T(), rel, doc, s)
        out[rel] = (tmp / rel).read_bytes()
        again, _ = pm.load(ZA_ROOT, T(), rel)
        require(again == doc, f'{rel} did not read back')
        report.setdefault('tables', {})[rel] = mod.used.get(rel, 'za-root')
    files.update(out)
    files[ENCOUNT], report['encount'] = encount(mod.read(ENCOUNT), forms)
    report['encount_from'] = mod.used.get(ENCOUNT)
    return files, report


def encount(raw, forms):
    import W9_boss_build as b
    from W9_flat import Schema
    from W9_flat_write import encode
    from XD4_titan_scale import rows
    schema = Schema((b.ZA / (b.T['encount'] + '.bfbs')).read_bytes())
    data = schema.decode(raw, enum_names=False)
    by_stem = {v[1]: dev for dev, v in TITANS.items()}
    edited = {}
    for r in rows(data):
        stem, _, phase = r['id'].removeprefix('btl_ect_pld_').rpartition('_')
        if stem in by_stem:
            require(r['devNo'] == by_stem[stem] and not r.get('formNo'), f'{r["id"]}: unexpected dev/form')
            r['formNo'], r['oyabunProbability'] = forms[by_stem[stem]], 0.0
            r['talentScale'] = 0 if phase == '01' else 255
            edited[r['id']] = [r['formNo'], r['talentScale']]
    require(len(edited) == 11, f'expected 11 Titan rows: {sorted(edited)}')
    body = encode(schema, data)
    back = {r['id']: r for r in rows(schema.decode(body, enum_names=False))}
    old = {r['id']: r for r in rows(schema.decode(raw, enum_names=False))}
    require(all(back[k] == v for k, v in old.items() if k not in edited), 'non-Titan encount rows changed')
    require(all([back[k]['formNo'], back[k]['talentScale']] == v and back[k]['oyabunProbability'] == 0.0
                for k, v in edited.items()), 'Titan rows did not read back')
    return body, {'base_sha256': sha256(raw).hexdigest(), 'rows': edited}


if __name__ == '__main__':
    files, report = build()
    if sys.argv[1:] == ['stage']:
        require(not (OUT / 'romfs').exists(), f'{OUT} exists')
        for rel, body in files.items():
            t = OUT / 'romfs' / rel
            t.parent.mkdir(parents=True, exist_ok=True)
            t.write_bytes(body)
        report['files'] = {rel: {'size': len(x), 'sha256': sha256(x).hexdigest()} for rel, x in files.items()}
        (OUT / 'manifest.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(json.dumps({k: (v['form'], v['cfg']['titan'], len(v['base_copied']), v['plain_from'])
                      for k, v in report['titans'].items()}))
    print(len(files), 'files; tables from', report['tables'], '; encount from', report['encount_from'])
