"""W24 stage: W6C stage -05 (talk rows ahead of the stock wildcard) with the converted SV NPCs.

  * Nemona drawn by the converted SV Nemona (template 2040) and moved next to the Poco-arrival Youngster
    (4 units north of it), so one arrival frames both; her talk / battle / victory rows are W6C's unchanged.
  * Youngster npc_pld_w6_a01_tanpan drawn by the converted SV Youngster (2360); Student npc_pld_w6_a01_schgirl by
    the converted SV Student (2680). The other two route trainers keep their -05 stand-ins.
  * npc_object_template_data gets one 'uq' row per converted character (stock rows unchanged, re-encoded through
    the table's own .bfbs); npc_asset_data gets W6C's generated appearance aliases for the new template ids.
  * Spawners keep the stock GluePlugin type and get placement_npc_spawner_transform rows (W6C Fix 1/2 rules).

  W24_stage.py --stage | --check | --verify   -> D:/.../private/w24/stage-01/overlay (mod w24-sv-npcs)
  --verify also rebuilds the three character packs (W24_convert.check) - the staging spec runs it.
No game, no native job, no compiler, no lock.
"""
import json
import os
import shutil
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import W6C_build as B  # noqa: E402
import W24_convert as C  # noqa: E402
from W9_flat import Schema  # noqa: E402
from W9_flat_write import encode  # noqa: E402

STAGE = 'paldea-w24-sv-npcs-01'
OUT = C.X.W24 / 'stage-01'
OVERLAY = OUT / 'overlay'
MOD = 'w24-sv-npcs'
ROMFS = OVERLAY / 'mods' / MOD / 'romfs'
OBJTEMP = 'world/ik_data/field/npc/npc_object_template_data/npc_object_template_data/npc_object_template_data'
PACKS = ('nemona', 'youngster', 'student')
MODELS = {'npc_pld_w6_a01_tanpan': C.CHARS['youngster']['template_id'],
          'npc_pld_w6_a01_tanpan1': 126,                                    # -05 stand-in kept
          'npc_pld_w6_a01_schgirl': C.CHARS['student']['template_id']}
NEMONA_OFFSET = (0.0, -4.0)     # from the Poco-arrival Youngster (x, z); the arrival is 1 unit +x of Nemona


def _sha(b):
    return sha256(b).hexdigest()


def build_objtemp():
    schema = Schema(B._za(OBJTEMP + '.bfbs'))
    base = B._za(OBJTEMP + '.bin')
    v = schema.decode(base)
    stock = json.loads(json.dumps(v))
    ids = {r['id'] for r in v['root']}
    rows = []
    for key in PACKS:
        c = C.CHARS[key]
        row = {'id': c['template_id'], 'path': f"world/ik_obj_template/npc/{c['new']}_/{c['new']}.trsot", 'type': 'uq'}
        if row['id'] in ids:
            raise ValueError(f'template id {row["id"]} already used')
        v['root'].append(row)
        rows.append(row)
    out = encode(schema, v)
    back = schema.decode(out)
    if back['root'][:len(stock['root'])] != stock['root'] or back['root'][len(stock['root']):] != rows:
        raise ValueError('npc_object_template_data: stock rows changed or new rows did not read back')
    return out, rows


def build():
    B.use_stage(B.TRAINER_STAGE_05)
    saved = (B.NEMONA, B.FIX3_MODELS, B.placements)
    try:
        n = list(B.NEMONA)
        n[4] = C.CHARS['nemona']['template_id']
        B.NEMONA = tuple(n)
        B.FIX3_MODELS = dict(MODELS)
        orig = saved[2]

        def placements():
            pos, by = orig()
            x, y, z = pos['npc_pld_w6_a01_tanpan']
            nx, nz = x + NEMONA_OFFSET[0], z + NEMONA_OFFSET[1]
            pos['npc_pld_w6_nemona'] = [nx, B.ground_y(nx, nz, y), nz]
            return pos, by
        B.placements = placements
        files, manifest = B.build()
    finally:
        B.NEMONA, B.FIX3_MODELS, B.placements = saved
    files[OBJTEMP + '.bin'], rows = build_objtemp()
    packs = {}
    for key in PACKS:
        pm = json.loads((C.CHARS_ROOT / key / 'pack-manifest.json').read_text(encoding='utf-8'))
        for rel, row in pm['files'].items():
            raw = (C.CHARS_ROOT / key / 'romfs' / rel).read_bytes()
            if _sha(raw) != row['sha256']:
                raise ValueError(f'{key}: pack file changed {rel}')
            if rel in files:
                raise ValueError(f'clash {rel}')
            files[rel] = raw
        packs[key] = {'files': len(pm['files']), 'template': pm['template'], 'host': pm['host'],
                      'clips': pm['clips'], 'helpers': pm['helpers']}
    manifest.update({
        'mod': MOD, 'stage': STAGE, 'base_stage': B.TRAINER_STAGE_05, 'qa_only': True,
        'files': {k: {'bytes': len(v), 'sha256': _sha(v)} for k, v in sorted(files.items())},
        'replaces_members': manifest['replaces_members'] + [OBJTEMP + '.bin'],
        'w24': {'templates': rows, 'models': {**MODELS, 'npc_pld_w6_nemona': C.CHARS['nemona']['template_id']},
                'packs': packs, 'nemona_offset_from_tanpan_xz': list(NEMONA_OFFSET)},
        'native_verified': False,
    })
    return files, manifest


def stage():
    files, manifest = build()
    if OUT.exists():
        raise FileExistsError(f'{OUT} exists; use --check (stages are never overwritten)')
    for rel, raw in files.items():
        t = ROMFS / rel
        lt = '\\\\?\\' + str(t.resolve())
        os.makedirs(os.path.dirname(lt), exist_ok=True)
        with open(lt, 'xb') as f:
            f.write(raw)
    (OVERLAY / 'mods' / MOD / 'mod.json').write_text(json.dumps(
        {'name': MOD, 'author': 'W24 (private)', 'version': '0.1',
         'description': 'SV NPC models on Z-A NPC animation (private QA build, includes W6C -05 data)'}, indent=2) + '\n')
    (OVERLAY / 'overlay-manifest.json').write_text(json.dumps(manifest, indent=1) + '\n')
    return manifest


def check():
    files, manifest = build()
    staged = json.loads((OVERLAY / 'overlay-manifest.json').read_text())
    bad = [rel for rel, raw in files.items() if (ROMFS / rel).read_bytes() != raw]
    return {'files': len(files), 'mismatched': bad, 'manifest_equal': staged == json.loads(json.dumps(manifest))}


if __name__ == '__main__':
    if sys.argv[1:] == ['--stage']:
        m = stage()
        print(json.dumps({'stage': m['stage'], 'files': len(m['files']), 'npc_positions': m['npc_positions'],
                          'w24': m['w24']['templates']}, indent=1))
    elif sys.argv[1:] == ['--verify']:            # static staging check: every pack and the stage rebuild equal
        rs = [C.check(k) for k in PACKS]
        r = check()
        print(json.dumps({'packs': rs, 'stage': r}))
        raise SystemExit(1 if any(x['mismatched'] or x['extra'] for x in rs) or r['mismatched']
                         or not r['manifest_equal'] else 0)
    elif sys.argv[1:] == ['--check']:
        r = check()
        print(json.dumps(r))
        raise SystemExit(1 if r['mismatched'] or not r['manifest_equal'] else 0)
