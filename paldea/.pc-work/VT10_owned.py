"""VT10: owned-copy adapters for the two VT install steps that read fixed QA paths (pattern: XW_house_owned.py).
The generators VT4_w6t_compass.py and VT7_league_delta.py are imported and run UNCHANGED; only their fixed paths are
rebound to arguments (install: the per-copy outputs of the steps that build them). No existing script is edited.

  w6t     VT4_w6t_compass --build: Compass trainer teams with W12 species restored
          --c-base/--c-r2/--s-base/--s-r2 STAGE   W6T stage folders (each holds overlay/), Compass and stock profile:
                                                  base = pre-Fix-20 (unstripped parties), r2 = the mounted -r2 build
          --w12 ROMFS                             the W12 03-c romfs (personal + catalogue; QA: the shared-build pin)
          --league ROMFS                          DK League romfs (report only)
          --out DIR                               output folder (its name is the layer name)
  league  VT7_league_delta --build: DK League as a delta
          --league ROMFS  --src ROMFS [--src ...]  (ek5 first, then the trainer stage, then the merged base; Z-A last)
          --repair JSON   --base ROOT [--base ...] roots that stand in for the shared build's proven mods (scene lookup)
          --out DIR
  repair  VT6_league --build: League rows repaired for the W12 pin (rows the League delta upserts)
          --w12 ROMFS  --league ROMFS  --trainer-waza JSON (W20 moves-08 trainer-waza)  --out DIR
  compare [w6t|league|repair] [--keep]   rebuild with today's QA inputs passed AS ARGUMENTS into
          D:/Games/Paldea/temp/vt/vt10-scratch and compare every output file byte for byte with the staged layer
          (private/vt4-w6t-compass-02, private/vt7-league-delta-01, private/vt6-league-repair-01); the scratch is deleted afterwards unless --keep.
Defaults of every argument = today's QA paths, so `compare` proves the rebinding changes no byte.
"""
import filecmp
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PRIV = Path('D:/Games/Paldea/pc-agent-20261114/private')
STORE = Path('D:/Games/Paldea/shared-build/store')
SCRATCH = Path('D:/Games/Paldea/temp/vt/vt10-scratch')
QA_W6T = {'c_base': PRIV / 'w6t-c-ds01-t1', 'c_r2': PRIV / 'w6t-c-ds01-t1-r2-tf22',
          's_base': PRIV / 'w6t-ds01-t1-tf7', 's_r2': PRIV / 'w6t-ds01-t1-r2-tf22',
          'w12': STORE / 'w12-sv-pokemon@e83ebd8ddf/romfs',
          'league': PRIV / 'chatgpt/DK/release/w6t-league-02-tf7/compass/romfs'}


def opts(argv, single, multi=()):
    out = {k: None for k in single}
    out.update({k: [] for k in multi})
    i = 0
    while i < len(argv):
        k = argv[i].lstrip('-').replace('-', '_')
        if k in multi:
            out[k].append(Path(argv[i + 1]))
        elif k in single:
            out[k] = Path(argv[i + 1])
        else:
            raise SystemExit(f'unknown option {argv[i]}')
        i += 2
    return out


def w6t(argv):
    o = opts(argv, ('c_base', 'c_r2', 's_base', 's_r2', 'w12', 'league', 'out'))
    o = {k: v or QA_W6T.get(k) for k, v in o.items()}
    assert o['out'] and not o['out'].exists(), f'--out missing or exists: {o["out"]}'
    import VT4_w6t_compass as V
    names = {'w6t-c-ds01-t1': o['c_base'], 'w6t-c-ds01-t1-r2-tf22': o['c_r2'],
             'w6t-ds01-t1-tf7': o['s_base'], 'w6t-ds01-t1-r2-tf22': o['s_r2']}
    assert {b for _, b, _, _ in V.PAIRS} | {r for _, _, r, _ in V.PAIRS} == set(names), 'VT4 PAIRS changed'
    V.PIN, V.LEAGUE = o['w12'], o['league'] / V.V3.REL
    V.P, V.NAME = o['out'].parent, o['out'].name
    V.OUT, V.REG = o['out'] / 'vxpatch', o['out'] / 'VX_candidates-fragment.json'
    V.stage = lambda name, mod: _stage(V, names[name], mod)        # same body as VT4.stage, root from the argument
    o['out'].mkdir(parents=True)
    sys.argv = ['VT4_w6t_compass.py', '--build']
    V.main()


def _stage(V, root, mod):
    body = (root / 'overlay/mods' / mod / 'romfs' / V.V3.REL).read_bytes()
    man = json.loads((root / 'overlay/overlay-manifest.json').read_text(encoding='utf-8'))
    return body, {t['sv_id']: t['trid'] for t in man['trainers']}


class Roots:
    """Stand-in for VT6_ingest_one.CaseProven: the first root holding rel (real-case path string)."""
    def __init__(self, roots):
        import VT6_ingest_one as O
        self.roots, self._real = roots, O.CaseProven.real.__get__(O.CaseProven.__new__(O.CaseProven))

    def get(self, rel):
        for r in self.roots:
            if (r / rel).is_file():
                return str(r), f'{r.as_posix()}/{self._real(r, rel)}'
        return None


def league(argv):
    o = opts(argv, ('league', 'repair', 'out'), ('src', 'base'))
    import VT7_league_delta as D
    o['league'] = o['league'] or D.LEAGUE
    o['src'] = o['src'] or D.SRC
    o['repair'] = o['repair'] or D.REPAIR
    assert o['out'] and not o['out'].exists(), f'--out missing or exists: {o["out"]}'
    D.LEAGUE, D.SRC, D.REPAIR, D.OUT = o['league'], list(o['src']), o['repair'], o['out']
    if o['base']:
        import VT6_ingest_one as O
        roots = Roots(o['base'])
        O.CaseProven = lambda *_a, **_k: roots
    D.main(['--build'])


def repair(argv):
    o = opts(argv, ('w12', 'league', 'trainer_waza', 'out'))
    import VT6_league as R
    import VT4_w6t_compass as V
    o['w12'] = o['w12'] or QA_W6T['w12']
    V.LEAGUE = (o['league'] or QA_W6T['league']) / V.V3.REL
    R.TW = o['trainer_waza'] or R.TW
    assert o['out'] and not o['out'].exists(), f'--out missing or exists: {o["out"]}'
    R.OUT = o['out']
    R.main(['--build', '--pin', str(o['w12'])])


def compare(argv):
    what = [a for a in argv if a in ('w6t', 'league', 'repair')] or ['w6t', 'league', 'repair']
    keep = '--keep' in argv
    ok = True
    for w in what:
        scratch = SCRATCH / {'w6t': 'vt4-w6t-compass-02', 'league': 'vt7-league-delta-01', 'repair': 'vt6-league-repair-01'}[w]
        ref = PRIV / scratch.name
        if scratch.exists():
            shutil.rmtree(scratch)
        scratch.parent.mkdir(parents=True, exist_ok=True)
        import subprocess
        if w == 'w6t':
            args = [f'--{k.replace("_", "-")}={v}' for k, v in QA_W6T.items()]
            args = sum(([a.split('=', 1)[0], a.split('=', 1)[1]] for a in args), [])
        elif w == 'repair':
            import VT6_league as R
            args = ['--w12', str(QA_W6T['w12']), '--league', str(QA_W6T['league']), '--trainer-waza', str(R.TW)]
        else:
            import VT7_league_delta as D
            args = ['--league', str(D.LEAGUE), '--repair', str(D.REPAIR)] + sum((['--src', str(s)] for s in D.SRC), [])
            if '--base' in argv:     # install form: proven = the src roots themselves
                args += sum((['--base', str(s)] for s in D.SRC), [])
        r = subprocess.run([sys.executable, '-B', __file__, w, *args, '--out', str(scratch)], cwd=HERE,
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
        if r.returncode:
            print(w, 'BUILD FAILED', r.stderr[-1500:])
            ok = False
            continue
        a = {p.relative_to(ref).as_posix() for p in ref.rglob('*') if p.is_file()}
        b = {p.relative_to(scratch).as_posix() for p in scratch.rglob('*') if p.is_file()}
        skip = {'manifest.json', 'VX_candidates-fragment.json', 'substitutions.json'}       # carry absolute input paths by design
        diff = sorted(x for x in (a & b) - skip if not filecmp.cmp(ref / x, scratch / x, shallow=False))
        only = sorted((a ^ b) - skip)
        man = ''
        if (ref / 'manifest.json').is_file() and (scratch / 'manifest.json').is_file():
            ja, jb = (json.loads((d / 'manifest.json').read_text(encoding='utf-8')) for d in (ref, scratch))
            man = 'manifest (report/stats) equal' if ja.get('report', ja.get('stats')) == jb.get('report', jb.get('stats')) \
                else 'manifest report DIFFERS'
        if (ref / 'substitutions.json').is_file() and (scratch / 'substitutions.json').is_file():
            ja, jb = (json.loads((d / 'substitutions.json').read_text(encoding='utf-8')) for d in (ref, scratch))
            same = all(ja[k] == jb[k] for k in ja if k != 'pin')
            man = 'substitutions (stats, subs, donor slots, fix19) equal' if same else 'substitutions DIFFER'
            diff += [] if same else ['substitutions.json']
        good = not diff and not only
        ok &= good
        print(f'{w}: {len(a & b) - len(skip & a & b)} files compared byte for byte, differing {len(diff)} {diff[:5]}, '
              f'only on one side {len(only)} {only[:5]}; {man} -> {"MATCH" if good else "MISMATCH"}')
        if not keep:
            shutil.rmtree(scratch)
    return ok


if __name__ == '__main__':
    cmd, rest = (sys.argv[1:2] or [''])[0], sys.argv[2:]
    if cmd == 'w6t':
        w6t(rest)
    elif cmd == 'league':
        league(rest)
    elif cmd == 'repair':
        repair(rest)
    elif cmd == 'compare':
        sys.exit(0 if compare(rest) else 1)
    else:
        raise SystemExit(__doc__)
