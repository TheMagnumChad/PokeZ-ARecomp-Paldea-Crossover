"""VT3: run an SV-reading generator with the Compass layer underneath, WITHOUT editing it (owner rule: SV + Compass).

Every Game('sv') read (read / read_required / pack members) and BI_items.read_members returns the Compass-applied
bytes for members sv_source.compass() provides; everything else stays plain Violet. Outputs must go to a NEW label.

  python VT3_compass_run.py --dry [GEN ...]           plain vs Compass rows of each generator's SV inputs (read-only)
  python VT3_compass_run.py GEN.py --set NAME=PATH [--set ...] [--in [MOD.]NAME=VALUE] [--game-output DIR]
        [--writers] [--guarded] [-- generator args]
        imports GEN, re-points module globals (OUT/STAGE...) and Game('sv') output, then calls its main().
        Refuses without --set/--game-output so stock outputs are never overwritten. Slot job when the generator is heavy.
"""
import importlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

# What each MISS generator reads that Compass changes, in the order a player meets it.
INPUTS = {
    'AD_opening_battles.py (feeds W6C_build)': ['world/data/trainer/trdata/trdata_array'],
    'BI_items.py': ['world/data/item/itemdata/itemdata_array'],
    'W16_extract.py': ['world/data/pokemon/wild/'],
    'W5SV_v3_build.py': ['world/data/system/object_generation_range/object_generation_range_array'],
    'W25b_tests.py': ['world/data/battle/eventBattlePokemon/eventBattlePokemon_array'],
    'W9_violet_dump.py (feeds Q_raid_sites)': ['world/data/battle/eventBattlePokemon/eventBattlePokemon_array',
                                                'world/data/trainer/trdata/trdata_array',
                                                'world/data/ajito/AjitoCommonLevel/AjitoCommonLevel_array',
                                                'world/data/raid/raid_enemy_0'],
    'UV_spawns.py': ['world/data/encount/point_data/point_data/encount_data_atlantis'],
}


WRITERS = False     # --writers: W13_compass_writers' applied personal + text banks on top of compass-applied


class _Union:
    def __init__(self, top, under):
        self.top, self.under = top, under

    def members(self):
        return set(self.top) | set(self.under.members())

    def read(self, member):
        p = self.top.get(member)
        return p.read_bytes() if p is not None else self.under.read(member)


def layer():
    from sv_source import compass, fixture_or_selected
    src = fixture_or_selected()
    base = compass(src)
    if not WRITERS:
        return base
    import W13_compass_writers as WR
    root = src.cache(WR.APPLIED, 'violet-fixture')
    if not (root / 'manifest.json').is_file():
        raise SystemExit(f'--writers: {root} not applied yet (W13_compass_writers.py --apply)')
    top = {f.relative_to(root / 'romfs').as_posix(): f for f in (root / 'romfs').rglob('*') if f.is_file()}
    return _Union(top, base)


def install(lay):
    """Patch W9_archive.Game (sv only) and BI_items.read_members to serve Compass members first."""
    import W9_archive as A
    by_hash = {A.fnv(m): m for m in lay.members()}
    orig_member, orig_read, orig_req = A.Game._member, A.Game.read, A.Game.read_required

    def body(self, key):
        return lay.read(by_hash[key]) if self.key in ('sv', 'violet') and key in by_hash else None

    def _member(self, pack, key):
        b = body(self, key)
        return (None, b) if b is not None else orig_member(self, pack, key)

    def read(self, path, pack=None):
        b = body(self, A.fnv(path))
        return b if b is not None else orig_read(self, path, pack)

    def read_required(self, path):
        b = body(self, A.fnv(path))
        return b if b is not None else orig_req(self, path)
    orig_owners = A.Game.owners

    def owners(self, paths):   # members Compass adds (e.g. 45 wild_pokemon_single_data) have no Violet pack
        out = orig_owners(self, paths)
        if self.key in ('sv', 'violet'):
            for p in paths:
                if not out.get(p) and A.fnv(p) in by_hash:
                    out[p] = ['compass']
        return out
    A.Game._member, A.Game.read, A.Game.read_required, A.Game.owners = _member, read, read_required, owners
    assert A.Game.read.__name__ == 'read'   # self-check: patched in place
    try:
        import BI_items as BI
    except ImportError:
        return
    orig_rm = BI.read_members

    def read_members(image, paths, **kw):
        out = orig_rm(image, paths, **kw)
        if 'violet' in str(image).casefold() or 'sv' in str(image).casefold():
            for p in paths:
                b = lay.read(p) if p in lay.members() else None
                if b is not None:
                    out[p] = b
        return out
    BI.read_members = read_members


def diff_rows(lay, stem):
    """(member, plain rows, compass rows, changed, added, removed) for a table stem or a folder prefix."""
    from W4_area_import import resolve
    from W9_flat import Schema
    members = sorted(m[:-4] for m in lay.members() if m.startswith(stem) and m.endswith('.bin'))
    out = []
    for m in members:
        got = resolve([m + '.bin', m + '.bfbs'], seconds=120, limit=64 << 20)
        plain, schema = got[m + '.bin'][1], got[m + '.bfbs'][1]
        comp = lay.read(m + '.bin')
        if schema is None:
            out.append((m, None, None, 'new member' if plain is None else 'changed bytes', '', ''))
            continue
        s = Schema(schema)
        a = s.decode(plain) if plain is not None else {}
        b = s.decode(comp)
        la = next((v for v in a.values() if isinstance(v, list)), None) if isinstance(a, dict) else None
        lb = next((v for v in b.values() if isinstance(v, list)), None)
        if lb is None:
            out.append((m, 1, 1, int(a != b), 0, 0))
            continue
        la = la or []
        key = next((k for k in ('trid', 'label', 'Id', 'id', 'devid', 'table_id', 'name', 'plibID', 'seriItemTableId') if lb and k in lb[0]), None)
        if key:
            A, B = {json.dumps(r.get(key)): r for r in la}, {json.dumps(r.get(key)): r for r in lb}
            ch = sum(1 for k in A if k in B and A[k] != B[k])
            out.append((m, len(la), len(lb), ch, len(set(B) - set(A)), len(set(A) - set(B))))
        else:
            ch = sum(1 for x, y in zip(la, lb) if x != y)
            out.append((m, len(la), len(lb), ch, max(0, len(lb) - len(la)), max(0, len(la) - len(lb))))
    return out


def dry(names):
    lay = layer()
    for gen, stems in INPUTS.items():
        if names and not any(gen.startswith(n) for n in names):
            continue
        print(f'== {gen}')
        for stem in stems:
            for m, na, nb, ch, add, rem in diff_rows(lay, stem):
                print(f'   {m.rsplit("/", 1)[-1]}: plain {na} rows, Compass {nb}; changed {ch}, added {add}, removed {rem}')


def run(argv):
    global WRITERS
    gen, sets, ins, gout, rest, guarded = argv[0], {}, {}, None, [], False
    i = 1
    while i < len(argv):
        if argv[i] == '--set':
            k, v = argv[i + 1].split('=', 1)
            sets[k] = Path(v)
            i += 2
        elif argv[i] == '--in':      # input global (may exist): NAME=VALUE; '/' in VALUE -> Path, else str (e.g. a sha)
            k, v = argv[i + 1].split('=', 1)
            ins[k] = Path(v) if '/' in v else v
            i += 2
        elif argv[i] in ('--guarded', '--writers'):   # guarded: the generator itself refuses to overwrite (e.g. 'xb')
            guarded |= argv[i] == '--guarded'
            WRITERS |= argv[i] == '--writers'
            i += 1
        elif argv[i] == '--game-output':
            gout = Path(argv[i + 1])
            i += 2
        elif argv[i] == '--':
            rest = argv[i + 1:]
            break
        else:
            raise SystemExit(f'unknown option {argv[i]}')
    if not sets and not gout and not guarded:
        raise SystemExit('REFUSED: give --set OUT=<new label> and/or --game-output <new dir>; stock outputs stay')
    for p in [*sets.values(), *([gout] if gout else [])]:
        if p.exists():
            raise SystemExit(f'REFUSED: {p} exists; pick a new label')
    install(layer())
    if gout:
        import W9_archive as A
        orig_init = A.Game.__init__

        def init(self, key, *, source=None, output=None, image=None):
            orig_init(self, key, source=source, output=gout if key in ('sv', 'violet') else output, image=image)
        A.Game.__init__ = init
    mod = importlib.import_module(Path(gen).stem)
    for k, v in [*sets.items(), *ins.items()]:
        owner, name = (importlib.import_module(k.rsplit('.', 1)[0]), k.rsplit('.', 1)[1]) if '.' in k else (mod, k)
        if not hasattr(owner, name):
            raise SystemExit(f'{owner.__name__} has no global {name}')
        setattr(owner, name, v)
    sys.argv = [gen, *rest]
    main = getattr(mod, 'main', None)
    if main is not None:
        return main(sys.argv) if main.__code__.co_argcount else main()
    # no main(): run the script's own `if __name__ == '__main__':` block in the (re-pointed) module namespace
    import ast
    src = Path(mod.__file__).read_text(encoding='utf-8')
    block, = (n for n in ast.parse(src).body if isinstance(n, ast.If) and "'__main__'" in ast.unparse(n.test))
    exec(compile(ast.Module(block.body, []), mod.__file__, 'exec'), mod.__dict__)


if __name__ == '__main__':
    if sys.argv[1:2] == ['--dry']:
        dry(sys.argv[2:])
    else:
        run(sys.argv[1:])
