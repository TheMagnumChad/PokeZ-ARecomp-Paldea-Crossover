"""VY round 9: W24 character packs keep stock Z-A internal texture names (cm_eye_*, cm_hr_*) inside files
renamed to sv_cm_*.bntx; Z-A resolves textures by internal name (VY_tex_names), so after a reload the stock
player texture can replace the NPC's (Nemona's eyes going white after battle).
Materials bind by FILE name (sv_cm_*.bntx in .trmtr), so only the .bntx changes.

Rename (same length): 'cm_eye' -> 'e' + template id + '_', 'cm_hr_' -> 'h' + template id + '_'
  e.g. cm_eye_default00_alb -> e4003__default00_alb, cm_hr_hairstyle00_nrm -> h4003_hairstyle00_nrm
Usage: VY_char_tex_names.py PACK_MODEL_DIR OUT_ROMFS JSON   |   --count W24_ROOT
"""
import hashlib
import json
import re
import sys
from pathlib import Path

from VY_tex_names import rename

PREFIX = {'cm_eye': 'e{tid}_', 'cm_hr_': 'h{tid}_'}


def new_name(old, tid):
    for p, q in PREFIX.items():
        if old.startswith(p):
            n = q.format(tid=tid) + old[len(p):]
            assert len(n) == len(old)
            return n
    return None


def stock_named(model_dir):
    """[(file, internal name)] for files whose internal name is a stock cm_* name differing from the file stem."""
    import W12_env
    W12_env.toolkit()
    import za_formats as zf
    out = []
    for f in sorted(Path(model_dir).glob('*.bntx')):
        for t in zf.Bntx(f.read_bytes()).textures:
            if t.name.startswith('cm_') and t.name != f.stem:
                out.append((f, t.name))
    return out


def build(model_dir, out_romfs, json_path):
    model_dir = Path(model_dir)
    tid = re.match(r'tr(\d{4})_', model_dir.name).group(1)
    rel_dir = model_dir.relative_to(model_dir.parents[2])          # ik_chara/model_uq/<template>
    rows = {}
    for f, old in stock_named(model_dir):
        new = new_name(old, tid)
        assert new, f'{old}: no rename rule'
        raw = f.read_bytes()
        body = rename(raw, old, new)
        dst = Path(out_romfs) / rel_dir / f.name
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(body)
        rows[(rel_dir / f.name).as_posix()] = {'old': old, 'new': new, 'bytes': len(body),
                                              'src_sha256': hashlib.sha256(raw).hexdigest(),
                                              'sha256': hashlib.sha256(body).hexdigest()}
    Path(json_path).write_text(json.dumps({'source': str(model_dir), 'VH_EXTRA': [str(out_romfs)], 'files': rows,
                                           'expect': 'Nemona eyes/hair keep their own textures after battle'}, indent=1))
    return rows


def count(w24_root):
    packs = {}
    for d in Path(w24_root).glob('*/*/romfs/ik_chara/model_uq/*'):
        n = len(stock_named(d))
        if n:
            packs[f'{d.parents[3].name}/{d.parents[2].name}'] = n
    return packs


if __name__ == '__main__':
    assert new_name('cm_eye_default00_alb', '4003') == 'e4003__default00_alb'
    assert new_name('cm_hr_hairstyle00_nrm', '4003') == 'h4003_hairstyle00_nrm'
    if sys.argv[1] == '--count':
        p = count(sys.argv[2])
        sets = sorted({k.split('/')[0] for k in p})
        print(f'{len(p)} template dirs in {len(sets)} pack sets carry stock cm_* names; files {sum(p.values())}')
        Path('D:/Games/Paldea/temp/vy9-char-names.txt').write_text('\n'.join(f'{k} {v}' for k, v in sorted(p.items())))
    else:
        r = build(*sys.argv[1:4])
        print(len(r), [v['new'] for v in r.values()])
