"""XA: per-tile navmesh files for the streaming probe (04_01 | 05_01), static.

Step 1 (this file, now): one navmesh stage PER TILE (XA_navmesh build, names p1_wrlv_xatl_XXYY, 17 chars), NOT joined
across the tile border, plus SV's own cross-section connection list for the pair (from ter_navmesh's streamingSets:
which SV sections touch across x = 2500 and how many face/edge connections) written to
private/xa-nav-tiles-01/connections.json, mapped to our per-tile faces where the edge survived the clip.
Step 2 (NOT done; needs type authoring): write those connections into each file's hkaiNavMesh.streamingSets and append
the hkaiStreamingSet / ::NavMeshConnection / hkaiAnnotatedStreamingSet type bodies to each file's TCM0 compendium
(Z-A's executable has the code and reflection; no stock file carries the types). Until then the two files only show
HOW Z-A numbers separately loaded instances (XA_navtrace_uid) and that a path does NOT cross the border (baseline).
  XA_navmesh_tiles.py build [--tiles 04_01 05_01] [--base ROMFS]
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
OUT = PRIV / 'xa-nav-tiles-01'


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['build'])
    ap.add_argument('--tiles', nargs='+', default=['04_01', '05_01'])
    ap.add_argument('--base', default=str(PRIV / 'vp-overlays/vhn-g-84f11e411e/romfs'))
    a = ap.parse_args(argv)
    import UI_navmesh as U
    import XA_navmesh as X
    OUT.mkdir(parents=True, exist_ok=True)
    stages = {}
    for t in a.tiles:
        name = f'p1_wrlv_xatl_{t.replace("_", "")}'
        out = OUT / t
        if not out.exists():
            r = subprocess.run([sys.executable, '-B', str(HERE / 'XA_navmesh.py'), 'build', '--tiles', t, '--name', name,
                                '--out', str(out), '--base', a.base], capture_output=True, text=True)
            last = (r.stdout.strip().splitlines() or ['{}'])[-1]
            errs = json.loads(last).get('errors', ['?']) if last.startswith('{') else ['?']
            ok = r.returncode == 0 or (errs and all(e.startswith('court height') for e in errs))  # court point is in 05_01 only
            print(t, 'built' if ok else 'FAIL', last[:160])
            if not ok:
                return 1
        stages[t] = str(out / 'xa-overlay.json')
    tg = U.H.Tagfile(U.sv_member(U.SV_AREAS['p1_wrlv'][0]))
    navs = U.sv_navs(tg)
    uid_sets = {t: X.section_uids([b for b, _ in X.tile_boxes([t]).values()]) for t in a.tiles}
    links, pairs = U.sv_links(tg, navs)
    t0, t1 = a.tiles[:2]
    cross = [l for l in links if (l[0] in uid_sets[t0] and l[2] in uid_sets[t1]) or (l[0] in uid_sets[t1] and l[2] in uid_sets[t0])]
    rep = {'tiles': a.tiles, 'stages': stages, 'sv_sections': {t: sorted(u) for t, u in uid_sets.items()},
           'sv_connections_across_pair': len(cross), 'sv_connections_sample': cross[:10],
           'streaming_sets_written': False,
           'mount': 'both stage xa-overlay.json files, then XA_root_compose2 output LAST (each stage carries base+2 links)'}
    (OUT / 'connections.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    print(json.dumps({k: rep[k] for k in ('tiles', 'sv_connections_across_pair', 'streaming_sets_written')}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
