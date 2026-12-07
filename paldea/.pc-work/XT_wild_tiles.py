"""XT round 30: the XT wild chain (XT_ao_rules rebuild: AO Compass stage + HX merge + XT_wild_paldea2 groups) for a
SUBSET of Paldea tiles, for the install helper's first outdoor set (Set 1 walk tiles 04_01, 05_01: 1,153 of 62,133
Compass points). Same rules (water substances, named-location join); AO.regions is wrapped so the Paldea point table
holds only the points in the given tiles (tile = floor(x/500)_floor(-z/500)); the roster is whole. Each set writes its
own NEW folders: private/w5/ao-spawn-<REV>, private/w5/wrlv-04t<TAG>-violet-compass-pw, private/xt-wild-paldea-04t<TAG>.
The later full build (xt-wild-paldea-04g) replaces it; never stack the two (each carries whole tables).
Ends with XT_version_check on the output; with two tiles most exclusive lines have no point there, so the check is
REPORT-ONLY here (exit 0) and gates only the full build.
Usage: XT_wild_tiles.py REV TAG TILE [TILE...]      e.g.  XT_wild_tiles.py 98 s1 04_01 05_01   (slot job)
"""
import math, subprocess, sys, time, types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def main(rev, tag, tiles):
    import AO_build_spawns as AO
    t0 = time.time()
    orig = AO.regions
    keep = set(tiles)

    def regions(g, needed, **k):
        src, prov = orig(g, needed, **k)
        if 'paldea' in src:
            pts, ro = src['paldea']
            pts = [p for p in pts if f'{math.floor(p[0][0] / 500):02}_{math.floor(-p[0][2] / 500):02}' in keep]
            src = dict(src, paldea=(pts, ro))
        return src, prov
    AO.regions = regions
    s = (HERE / 'XT_ao_rules.py').read_text(encoding='utf-8')
    out = f'xt-wild-paldea-04t{tag}'
    for a, b in (("'ao-spawn-97' if preview else 'ao-spawn-96'", f"'ao-spawn-{int(rev) + 1}' if preview else 'ao-spawn-{rev}'"),
                 ("'wrlv-04-violet-compass-pw-preview' if preview else 'wrlv-04-violet-compass-pw'",
                  f"'wrlv-04t{tag}-violet-compass-pw-preview' if preview else 'wrlv-04t{tag}-violet-compass-pw'"),
                 ("PRIV / 'w5/wrlv-04-violet-compass-pw'\"", f"PRIV / 'w5/wrlv-04t{tag}-violet-compass-pw'\""),
                 ("OUT = PRIV / 'xt-wild-paldea-04'\"", f"OUT = PRIV / '{out}'\""),
                 ("print(OUT / 'xt-wild-paldea-04.json')\"", f"print(OUT / '{out}.json')\""),
                 ("(OUT / 'xt-wild-paldea-04.json')\"", f"(OUT / '{out}.json')\"")):
        assert s.count(a) == 1, a
        s = s.replace(a, b)
    m = types.ModuleType('XT_ao_rules_tiles')
    m.__file__ = str(HERE / 'XT_ao_rules.py')
    exec(compile(s.replace("if __name__ == '__main__':", 'if False:'), 'XT_ao_rules_tiles', 'exec'), m.__dict__)
    m.rebuild()
    print(f'[xt-wild-tiles] {out} tiles {sorted(keep)} built in {time.time() - t0:.0f} s')
    subprocess.run([sys.executable, '-B', 'XT_version_check.py', out], cwd=HERE)   # report only


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
