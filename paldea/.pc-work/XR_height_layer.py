"""XR: Pokedex-height scale layer for the first-area species + starters (PROPOSAL, not applied; static).

Per species: factor f = proposed base / current base (XR_height.py, height-accuracy.json; a normal individual = the
mean of trpokecfg slots 1/2, inferred). Written: .trpokecfg slots 1/2 x f (the +-10% spread kept around the new
mean) and _oybn.trpokecfg slots 1/2 x f (alpha stays the same multiplier on the corrected base); _bousou (Titan,
W9 copy of the plain cfg) x f where it exists. Nothing else: stock normal vs alpha cfgs differ ONLY in slots 0-2
(339 species), with the same camera slots 3-12, look-at, footstep and hit-body files at ~1.65x size, so those
follow scale automatically (inferred; slot 3 tracks the model FILE height r=-0.83, not the in-game height).
Sources = the files the zoo spec mounts (xr-first-areas-01's, else the store pin's). Output: private/NAME (+ NAME.json
in the first-areas manifest format: files {path: {bytes, sha256, from}}), mount AFTER xr-first-areas-01.
Usage: XR_height_layer.py NAME"""
import hashlib, json, struct, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from XR_w12_cfg import field, root  # noqa: E402

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
FA = PRIV / 'xr-first-areas-01/romfs'
STORE = Path('D:/Games/Paldea/shared-build/store/w12-sv-pokemon@e83ebd8ddf/romfs')
TABLE = Path('D:/Games/Paldea/temp/xr/height-accuracy.json')
# species -> (proposed base or None = keep, reason). Rule value unless noted (XR_height.py classes).
PLAN = {
    'Sprigatito': (None, 'rule'), 'Fuecoco': (None, 'rule'), 'Quaxly': (None, 'rule'), 'Lechonk': (None, 'rule; rest pose (battle-wait posing artefact)'),
    'Nymble': (None, 'rule'), 'Pawmi': (None, 'rule'), 'Wingull': (None, 'rule: body length (winged)'),
    'Buizel': (None, 'rule'),
    'Hoppip': (None, 'rule counts the leaves (0.85 m posed): CHECK BY EYE in the zoo'),
    'Skwovet': (0.30 / 0.353, 'manual: standing height 0.353 m (the tail made it "length" 0.83 m)'),
    'Tarountula': ('keep', 'KEPT: body vs silk/thread-ball meshes ambiguous (0.16-0.45 m); check by eye'),
}


def scale_slots(raw, f):
    d = bytearray(raw)
    out = []
    for k in (1, 2):
        a = field(d, root(d), k)
        v = struct.unpack_from('<f', d, a)[0]
        struct.pack_into('<f', d, a, v * f)
        out.append(round(v * f, 4))
    return bytes(d), out


def main(name):
    out = PRIV / name
    assert not out.exists(), f'{out} exists'
    rows = {r['name']: r for r in json.loads(TABLE.read_text()) if r['src'] == 'port' and r.get('dex_m')}
    files, report = {}, []
    for sp, (prop, why) in PLAN.items():
        r = rows[sp]
        f6, stem = r['folder'][:6], r['folder']
        if prop == 'keep':
            report.append(dict(species=sp, folder=stem, factor=1.0, why=why, before_m=r['ingame_now_m'], after_m=r['ingame_now_m'],
                               dex_m=r['dex_m']))
            continue
        base_prop = prop if prop else r['base_prop']
        f = base_prop / r['base_now']
        for suf in ('', '_oybn', '_bousou'):
            rel = f'ik_pokemon/data/{f6}/{stem}/{stem}{suf}.trpokecfg'
            src = FA / rel if (FA / rel).is_file() else STORE / rel
            if not src.is_file():
                continue
            body, rng = scale_slots(src.read_bytes(), f)
            t = out / 'romfs' / rel
            t.parent.mkdir(parents=True, exist_ok=True)
            t.write_bytes(body)
            files[rel] = {'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest(),
                          'from': f"{'xr-first-areas-01' if src.is_relative_to(FA) else 'store w12-sv-pokemon@e83ebd8ddf'} x{f:.4f}",
                          'slots_1_2': rng}
        meas = r['measured'] if not prop else 0.353
        report.append(dict(species=sp, folder=stem, factor=round(f, 4), why=why, dex_m=r['dex_m'],
                           before_m=round(r['base_now'] * meas, 3), after_m=round(base_prop * meas, 3),
                           alpha_before_m=round((r['alpha_now'] or 0) * meas, 3),
                           alpha_after_m=round((r['alpha_now'] or 0) * f * meas, 3)))
    (out / f'{name}.json').write_text(json.dumps({'source': 'XR_height_layer.py', 'proposal': True,
        'mount_after': 'xr-first-areas-01', 'species': report, 'files': files}, indent=1))
    for x in report:
        print(x)
    print(out, len(files), 'files')


if __name__ == '__main__':
    main(sys.argv[1])
