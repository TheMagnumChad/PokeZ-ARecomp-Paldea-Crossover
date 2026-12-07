"""XR: composed source tree for a W12P re-pack, so packed species carry the XR fixes.
With LARECOMP_W12P_PACKS=1 the packed copy wins over every loose file of the same path (W12P_fs_packs.c:252
w12p_keep keeps member hashes listed in the served data.trpfd; header lines 13-15), so XR layers mounted loose are
ignored for packed species. Rule: packs are built from the post-fix folders. This writes <out>/romfs = the revision's
own source tree (w12p.json source_root: FP/w12 for -02) for the folders that a given W12P revision packs, with the XR layers applied in mount order (later wins); unchanged files are
hard links (same volume, no copy). The lead then runs W12P_pack.write_revision(<out>, ...) under a new revision.
Usage: XR_w12p_source.py <w12p revision dir> <out dir> [layer ...]
Default layers: xr-w12-mats-01 xr-w12-cfg-all-02 xr-w12-lookat-all-02 xr-w12-slots-all-01"""
import json, os, re, shutil, sys
from pathlib import Path

PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
W12 = PRIV / 'w12/mods/w12-sv-pokemon'
DEFAULT = ['xr-w12-mats-01', 'xr-w12-cfg-all-02', 'xr-w12-lookat-all-02', 'xr-w12-slots-all-01']


def packed_folders(rev):
    s = (Path(rev) / 'w12p' / 'w12p.json').read_text(encoding='utf-8')
    return sorted(set(re.findall(r'ik_pokemon/data/(pm\d{4})/(pm\d{4}_\d\d_\d\d)', s)))


def main(rev, out, layers):
    out = Path(out)
    rec = json.loads((Path(rev) / 'w12p' / 'w12p.json').read_text(encoding='utf-8'))
    base = Path(rec.get('source_root') or W12)     # -02 was packed from FP/w12 (texture-recovered), not the W12 mod
    assert not out.exists(), out
    folders = packed_folders(rev)
    n_link = n_fix = 0
    for top, f in folders:
        src = base / 'romfs/ik_pokemon/data' / top / f
        dst = out / 'romfs/ik_pokemon/data' / top / f
        dst.mkdir(parents=True)
        for p in src.rglob('*'):
            if p.is_file():
                q = dst / p.relative_to(src)
                q.parent.mkdir(parents=True, exist_ok=True)
                os.link(p, q)
                n_link += 1
        for layer in layers:
            lsrc = PRIV / layer / 'romfs/ik_pokemon/data' / top / f
            if lsrc.is_dir():
                for p in lsrc.rglob('*'):
                    if p.is_file():
                        q = dst / p.relative_to(lsrc)
                        if q.exists():
                            q.unlink()          # break the hard link: never write through to the W12 mod
                        shutil.copyfile(p, q)
                        n_fix += 1
    (out / 'xr-w12p-source.json').write_text(json.dumps({'revision': str(rev), 'base': str(base), 'layers': layers,
                                                         'folders': [f for _, f in folders]}, indent=1))
    print('folders', len(folders), 'linked', n_link, 'fixed files', n_fix, '->', out)


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], a[1], a[2:] or DEFAULT)
