"""W24 v3 check stage: W6C stage -05 (as W24_stage / stage-01) drawn with the W24b v3 packs (w24-convert3-01).

  * Nemona = v3 base tr0040_friend-tr0040_00 (template 4003: Havok hair -> Z-A spring chains, joint eye look-at on
    left/right_eyeball_segoff, retimed ballthrow01), 4 units north of the Poco-arrival Youngster (as stage-01).
  * Three route trainers in three different SV skin tones, all >= 4 units from the arrival point (1 unit +x of
    Nemona), so the four facing taps of the talk route only reach Nemona:
      npc_pld_w6_a01_tanpan   Youngster race02 (4339)  at its Poco-arrival spot (Nemona + (0, +4))
      npc_pld_w6_a01_tanpan1  Youngster race03 (4340)  moved to Nemona + (-3.5, -2.5)
      npc_pld_w6_a01_schgirl  Student   race01 (4485)  moved to Nemona + (+4.5, -2.5)
    Race templates are delta packs: their base packs (4088, 4145) are staged with them (no object-template row).
  * The infant keeps its -05 stand-in. Talk / battle / victory rows are W6C -05's, unchanged.

  W24_stage3.py --stage | --check     -> D:/.../private/w24/stage-v3-01/overlay (mod w24-sv-npcs-v3)
Pack files are hard links into private/w24/chars3 when the bytes match (no D: growth for ~25 MB of packs).
Static only: no game, native job, compiler or lock. Stages are never overwritten.
"""
import json
import os
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import W6C_build as B  # noqa: E402
# W24h: W24_convert3 now defaults to REV 03 (fixed .trmmt, chars3h). This builder reproduces the sealed v3-01 /
# v3s / bisect stages, so it keeps REV 01 unless a caller (W24_v3s: 02, W24h_stage: 03) set it first.
os.environ.setdefault('W24_C3_REV', '01')
import W24_convert3 as C3  # noqa: E402
from W9_flat import Schema  # noqa: E402
from W9_flat_write import encode  # noqa: E402

STAGE = 'paldea-w24-sv-npcs-v3-01'
OUT = C3.X.W24 / 'stage-v3-01'
OVERLAY = OUT / 'overlay'
MOD = 'w24-sv-npcs-v3'
ROMFS = OVERLAY / 'mods' / MOD / 'romfs'
OBJTEMP = 'world/ik_data/field/npc/npc_object_template_data/npc_object_template_data/npc_object_template_data'
NEMONA_KEY = 'tr0040_friend-tr0040_00'
CAST = {'npc_pld_w6_a01_tanpan': 'tr0360_tanpan-tr0360_00-race02',
        'npc_pld_w6_a01_tanpan1': 'tr0360_tanpan-tr0360_00-race03',
        'npc_pld_w6_a01_schgirl': 'tr0680_syouthf-tr0680_10_02-race01'}
NEMONA_OFFSET = (0.0, -4.0)                    # from the Poco-arrival Youngster (x, z), as stage-01
MOVED = {'npc_pld_w6_a01_tanpan1': (-3.5, -2.5),  # from Nemona (x, z); arrival is Nemona + (1, 0)
         'npc_pld_w6_a01_schgirl': (4.5, -2.5)}
MIN_GAP = 4.0                                  # every other cast NPC this far from the arrival point


def _sha(b):
    return sha256(b).hexdigest()


def _pm(key):
    return json.loads((C3.ROOT / key / 'pack-manifest.json').read_text(encoding='utf-8'))


def used_keys():
    return [NEMONA_KEY, *CAST.values()]


def build_objtemp(keys):
    schema = Schema(B._za(OBJTEMP + '.bfbs'))
    v = schema.decode(B._za(OBJTEMP + '.bin'))
    stock = json.loads(json.dumps(v))
    ids = {r['id'] for r in v['root']}
    rows = []
    for key in keys:
        row = dict(_pm(key)['template'])
        if row['id'] in ids:
            raise ValueError(f'template id {row["id"]} already used')
        ids.add(row['id'])
        v['root'].append(row)
        rows.append(row)
    out = encode(schema, v)
    back = schema.decode(out)
    if back['root'][:len(stock['root'])] != stock['root'] or back['root'][len(stock['root']):] != rows:
        raise ValueError('npc_object_template_data: stock rows changed or new rows did not read back')
    return out, rows


def build():
    tid = {k: C3.keys()[k]['template_id'] for k in used_keys()}
    models = {npc: tid[k] for npc, k in CAST.items()}
    B.use_stage(B.TRAINER_STAGE_05)
    saved = (B.NEMONA, B.FIX3_MODELS, B.placements)
    try:
        n = list(B.NEMONA)
        n[4] = tid[NEMONA_KEY]
        B.NEMONA = tuple(n)
        B.FIX3_MODELS = dict(models)
        orig = saved[2]

        def placements():
            pos, by = orig()
            x, y, z = pos['npc_pld_w6_a01_tanpan']
            nx, nz = x + NEMONA_OFFSET[0], z + NEMONA_OFFSET[1]
            pos['npc_pld_w6_nemona'] = [nx, B.ground_y(nx, nz, y), nz]
            for npc, (dx, dz) in MOVED.items():
                pos[npc] = [nx + dx, B.ground_y(nx + dx, nz + dz, y), nz + dz]
            ax, az = nx + 1.0, nz
            for npc in CAST:
                px, _, pz = pos[npc]
                if ((px - ax) ** 2 + (pz - az) ** 2) ** 0.5 < MIN_GAP:
                    raise ValueError(f'{npc} inside {MIN_GAP} units of the arrival point')
            return pos, by
        B.placements = placements
        files, manifest = B.build()
    finally:
        B.NEMONA, B.FIX3_MODELS, B.placements = saved
    files[OBJTEMP + '.bin'], rows = build_objtemp(used_keys())
    sources, packs = {}, {}
    for key in used_keys():
        pm = _pm(key)
        for pk in ([pm['base']] if pm.get('base') else []) + [key]:     # race template: base pack + delta
            pp = pm if pk == key else _pm(pk)
            for rel, row in pp['files'].items():
                src = C3.ROOT / pk / 'romfs' / rel
                raw = src.read_bytes()
                if _sha(raw) != row['sha256']:
                    raise ValueError(f'{pk}: pack file changed {rel}')
                if rel in files and files[rel] != raw:
                    raise ValueError(f'clash {rel}')
                if rel not in files:
                    files[rel], sources[rel] = raw, src
            packs[pk] = {'files': len(pp['files']), 'template': pp['template'], 'race': pp.get('race'),
                         'base': pp.get('base'), 'version': pp.get('version')}
    manifest.update({
        'mod': MOD, 'stage': STAGE, 'base_stage': B.TRAINER_STAGE_05, 'qa_only': True, 'rev': 'v3',
        'converter': C3.VERSION,
        'files': {k: {'bytes': len(v), 'sha256': _sha(v)} for k, v in sorted(files.items())},
        'replaces_members': manifest['replaces_members'] + [OBJTEMP + '.bin'],
        'w24': {'templates': rows, 'models': {**models, 'npc_pld_w6_nemona': tid[NEMONA_KEY]},
                'keys': {**CAST, 'npc_pld_w6_nemona': NEMONA_KEY}, 'packs': packs,
                'nemona_offset_from_tanpan_xz': list(NEMONA_OFFSET),
                'moved_from_nemona_xz': {k: list(v) for k, v in MOVED.items()}},
        'native_verified': False,
    })
    return files, manifest, sources


def stage():
    files, manifest, sources = build()
    if OUT.exists():
        raise FileExistsError(f'{OUT} exists; use --check (stages are never overwritten)')
    linked = 0
    for rel, raw in files.items():
        lt = '\\\\?\\' + str((ROMFS / rel).resolve())
        os.makedirs(os.path.dirname(lt), exist_ok=True)
        if rel in sources:
            os.link('\\\\?\\' + str(sources[rel].resolve()), lt)    # verified above: identical bytes
            linked += 1
        else:
            with open(lt, 'xb') as f:
                f.write(raw)
    (OVERLAY / 'mods' / MOD / 'mod.json').write_text(json.dumps(
        {'name': MOD, 'author': 'W24 (private)', 'version': '0.3',
         'description': 'SV NPC models v3 on Z-A NPC animation (private QA build, includes W6C -05 data)'},
        indent=2) + '\n')
    manifest['hardlinked_pack_files'] = linked
    (OVERLAY / 'overlay-manifest.json').write_text(json.dumps(manifest, indent=1) + '\n')
    return manifest


def check():
    files, manifest, _ = build()
    staged = json.loads((OVERLAY / 'overlay-manifest.json').read_text())
    staged.pop('hardlinked_pack_files', None)
    bad = [rel for rel, raw in files.items() if (ROMFS / rel).read_bytes() != raw]
    return {'files': len(files), 'mismatched': bad, 'manifest_equal': staged == json.loads(json.dumps(manifest))}


if __name__ == '__main__':
    if sys.argv[1:] == ['--stage']:
        m = stage()
        print(json.dumps({'stage': m['stage'], 'files': len(m['files']), 'linked': m['hardlinked_pack_files'],
                          'npc_positions': m['npc_positions'], 'w24': m['w24']['templates']}, indent=1))
    elif sys.argv[1:] == ['--check']:
        r = check()
        print(json.dumps({**r, 'mismatched': r['mismatched'][:5]}))
        raise SystemExit(1 if r['mismatched'] or not r['manifest_equal'] else 0)
    else:
        raise SystemExit(__doc__)
