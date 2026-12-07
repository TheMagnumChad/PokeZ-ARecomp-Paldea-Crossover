"""XD8: titan-scale-03 = XD7's Titan-only forms with SV's own on-screen Titan size, plus the build-order check.

Size: SV draws a Titan at its field actor's SRT scale x the model's file size (XD8_sv_sizes.py: Z-A serves the
byte-identical SV mesh extents for all six, so the Z-A cfg scale IS the SV SRT scale). Titan cfg slots 1/2 =
(phase-1 SRT, phase-2 SRT): Klawf 5/5, Bombirdier 5/5, Orthworm 5/8, Iron Treads 8/8, Dondozo 2.5/2.5, Tatsugiri 2/2;
the encount rows pick them with talentScale 0 (phase 1) / 255 (phase 2). No size roll, no dependence on the species'
normal Z-A size (Dondozo's stock 0.485 no longer matters).
Executable (XD8_bousou_xref.py): 0x4b0e88 maps variant 1/2/3 to "_bousou"/"_follower"/"_oybn" and calls 0x4b38cc,
which takes the path string at obj+0x48 (the loaded cfg path), cuts it at '.', and hashes
"data:/" + stem + suffix + ext. So `<config_path stem>_bousou.trpokecfg`: catalog config_path `..._titan.trpokecfg`
gives `..._titan_bousou.trpokecfg`, independent of the folder.
Served tables: the candidate group the run mounts (first), then the proven pin in host order (VX LazyProven).
manifest.json 'inputs' = sha256 of every served input at build time; `check` recomputes them (exit 1 on change).
usage: XD8_titan_scale3.py stage [--group DIR] [--out DIR]
       XD8_titan_scale3.py check [--group DIR] [--out DIR]     (default group: the XD Klawf chain's cgroup)"""
import json
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import XD7_titan_form as X7  # noqa: E402

STORE = Path('D:/Games/Paldea/shared-build/store')
XD_LAYERS = ['un-titans-06', 'un-titans-06-w12', 'w9-bosses-cr02', 'xd-event-compose-01']
OUT = Path('D:/Games/Paldea/pc-agent-20261114/private/xd/titan-scale-03')
TABLES = [X7.pm.PERSONAL, X7.pm.CATALOG, X7.pm.MODEL_PARAM, X7.pm.MOVE_PARAM, X7.ENCOUNT]


def pin_roots():
    cur = json.loads((X7.SB / 'current.json').read_text(encoding='utf-8'))
    order = [m for m in cur['mods_order'] if m in cur['mods']]
    return [Path(cur['mods'][m]) / 'romfs' for m in order + sorted(m for m in cur['mods'] if m not in order)]


def xd_group():
    """The cgroup whose group.json lists exactly the XD chain layers at their current store entries."""
    import VX_candidates as C
    want = sorted(C.ingested()[n].name for n in XD_LAYERS)
    for g in sorted(STORE.glob('cgroup@*'), key=lambda p: p.stat().st_mtime, reverse=True):
        if sorted(json.loads((g / 'group.json').read_text(encoding='utf-8'))['layers']) == want:
            return g
    raise ValueError(f'no cgroup for {want}: run the chain once (VX builds it at attach) or pass --group')


def arg(name, default):
    a = sys.argv
    return Path(a[a.index(name) + 1]) if name in a else default


def install_roots(group):
    X7.roots = lambda: [Path(group) / 'romfs'] + pin_roots()


def titan_cfg(plain, s1, s2):
    """Slots 1/2 = SV phase SRT scales, absolute (Z-A model extents == SV's, XD8_sv_sizes.py)."""
    import struct
    d = bytearray(plain)
    a1, a2 = X7.slot_addr(d, 1), X7.slot_addr(d, 2)
    X7.require(a1 and a2, 'cfg has no scale slots 1/2')
    old = [round(struct.unpack_from('<f', d, a)[0], 4) for a in (a1, a2)]
    struct.pack_into('<f', d, a1, s1)
    struct.pack_into('<f', d, a2, s2)
    X7.require(sum(x != y for x, y in zip(d, plain)) <= 8, 'cfg edit touched more than slots 1/2')
    return bytes(d), {'base': old, 'titan': [s1, s2]}


def inputs(group):
    """rel -> (source dir name, sha256) of every served file the build reads."""
    install_roots(group)
    mod, out = X7.Served(), {}
    rels = list(TABLES)
    for folder, *_ in X7.TITANS.values():
        model = folder.split('/')[1]
        rels += [f'{X7.DATA}{folder}/{model}{s}' for s in ['.trpokecfg', '.trmdl'] + X7.BASE_SUFFIXES]
    for rel in rels:
        body = mod.read(rel)
        out[rel] = None if body is None else [mod.used.get(rel), sha256(body).hexdigest()]
    return out


def check(out_dir, group):
    m = json.loads((Path(out_dir) / 'manifest.json').read_text(encoding='utf-8'))
    now = inputs(group)
    bad = {r: [v, now.get(r)] for r, v in m['inputs'].items() if now.get(r) != v}
    return bad


if __name__ == '__main__':
    cmd = sys.argv[1]
    group = arg('--group', None) or xd_group()
    out = arg('--out', OUT)
    if cmd == 'check':
        bad = check(out, group)
        print('OK: inputs unchanged since build' if not bad else json.dumps(bad, indent=1))
        raise SystemExit(1 if bad else 0)
    X7.require(cmd == 'stage' and not (out / 'romfs').exists(), f'usage, or {out} exists')
    install_roots(group)
    X7.titan_cfg = titan_cfg
    X7.OUT = out
    files, report = X7.build()
    report.update(group=Path(group).name, inputs=inputs(group),
                  files={rel: {'size': len(b), 'sha256': sha256(b).hexdigest()} for rel, b in files.items()})
    for rel, body in files.items():
        t = out / 'romfs' / rel
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_bytes(body)
    (out / 'manifest.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    tmp = out.parent / 'titan-scale-02-tmp'
    if tmp.exists():
        import shutil
        shutil.rmtree(tmp)
    print(json.dumps({k: (v['form'], v['cfg']) for k, v in report['titans'].items()}))
    print(len(files), 'files; group', Path(group).name, '; tables from', report['tables'])
