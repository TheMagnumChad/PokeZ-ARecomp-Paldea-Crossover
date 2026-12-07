"""XS: owned-copy adapter (XW_house_owned pattern) giving every XS step a private-root argument. The XS generators run
unchanged; after import, every module-level Path (and Path inside a dict/list/tuple) under the fixed private root
D:/Games/Paldea/pc-agent-20261114/private is rebased onto --root, in every loaded module (XS_*, UT, VB/TZ/UK/UY chain,
W24 packs). Functions that build paths from a module's PRIVATE global follow, as that global is rebased too.
No --root = today's private root (identity; reproduces the reference stages, so never run it on a queued stage).

    python -B XS_owned.py stage STEP --root DIR    STEP: xs-bases | xs-starfall-flags | xs-cass | xs-epilogue | xs-event-provider | ut-team-star
    python -B XS_owned.py plan  STEP --root DIR    rebinds + which inputs are missing under DIR (no staging)
Per game copy (XR_owned's --ws-in/--ws-out names, W21 output rule), repeatable, longest prefix wins:
    --ws-out REL / --ws-in REL   private/REL -> DIR/{ws}REL  ({ws} = sv_source.fixture_or_selected().workspace, '' on
                                 the fixture, so the reference run is unchanged; XS_WS=<rel/> overrides it for tests)
    --map REL=PATH               private/REL -> PATH (W21 expands {private}/{ws} in PATH: chatgpt/UT={private}/chatgpt/{ws}UT)
Unmapped private paths go to DIR/REL (this copy's shared, unkeyed layers such as w24/chars3g-full-02).
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
PRIVATE = FIXED = Path('D:/Games/Paldea/pc-agent-20261114/private')
STEPS = {  # step: (module, call(mod, root), env)   (the scripts' own __main__ dispatch, called directly)
    'xs-bases': ('XS_bases2', lambda m, r: m.X.stage(m.BASES, check=False),
                 {'W6T_PROFILE': 'stock', 'XS_BARRAGE': 'standin', 'XS_OPTION': '1'}),
    'xs-starfall-flags': ('XS_starfall_flags', lambda m, r: m.stage(), {}),
    'xs-cass': ('XS_cass', lambda m, r: m.stage(), {}),
    'xs-epilogue': ('XS_epilogue', lambda m, r: m.main(['--stage']), {'W6_TALK': 'tf21', 'XS_OPTION': '1'}),
    'xs-event-provider': ('XS_event_provider', lambda m, r: m.build(), {}),
    # UT's own generator (W21 step ut-team-star, reference_only there): owned here by the same rebinding
    'ut-team-star': ('UT_team_star', lambda m, r: m.stage(m.PACKS, root=m.ROOT), {'W6T_PROFILE': 'stock'}),
}


MAPS = {}                                           # REL (posix) -> Path


def ws_prefix(root):
    if os.environ.get('XS_WS'):
        return os.environ['XS_WS']
    from sv_source import fixture_or_selected
    ws = fixture_or_selected().workspace(Path(root))
    return '' if ws == Path(root) else ws.relative_to(root).as_posix() + '/'


def rebase(value, root):
    if isinstance(value, Path):
        try:
            rel = value.relative_to(FIXED).as_posix()
        except ValueError:
            return value
        hit = max((k for k in MAPS if rel == k or rel.startswith(k + '/')), key=len, default=None)
        if hit is None:
            return root / rel
        rest = rel[len(hit):].lstrip('/')
        return MAPS[hit] / rest if rest else MAPS[hit]
    if isinstance(value, dict):
        return {k: rebase(v, root) for k, v in value.items()}
    if isinstance(value, (list, tuple)) and not hasattr(value, '_fields'):
        return type(value)(rebase(v, root) for v in value)
    return value


def bind(root):
    """Rebase every loaded project module's private paths; returns [(module.attr, old, new)]."""
    out = []
    for name, mod in list(sys.modules.items()):
        f = getattr(mod, '__file__', None) or ''
        if not f or Path(f).resolve().parent != HERE or Path(f).stem == "XS_owned" or name == "__main__":
            continue
        for attr, value in list(vars(mod).items()):
            if attr.startswith('__') or callable(value) or type(value).__name__ == 'module':
                continue
            new = rebase(value, root)
            if new != value:
                setattr(mod, attr, new)
                out.append((f'{name}.{attr}', value, new))
    return out


def load(step, root):
    import importlib
    mod_name, call, env = STEPS[step]
    os.environ.update(env)
    mod = importlib.import_module(mod_name)
    return mod, call, bind(root) if root else []


def missing(rebinds):
    """Rebased inputs (anything not an XS output folder) that do not exist under the new root."""
    outs = ('xs-bases-02', 'xs-starfall-flags-01', 'xs-cass-01', 'xs-epilogue-01', 'xs-finale-0', 'xs-event-provider-01')
    seen = set()
    for _, _, new in rebinds:
        for p in (new.values() if isinstance(new, dict) else new if isinstance(new, (list, tuple)) else [new]):
            if isinstance(p, Path) and not any(o in p.as_posix() for o in outs) and not p.exists() and p not in seen:
                seen.add(p)
    return sorted(seen)


def main():
    cmd, step = sys.argv[1], sys.argv[2]
    root = Path(sys.argv[sys.argv.index('--root') + 1]) if '--root' in sys.argv else None
    a = sys.argv
    for i, k in enumerate(a):
        if k in ('--ws-in', '--ws-out'):
            MAPS[a[i + 1].strip('/')] = Path(root or FIXED) / (ws_prefix(root or FIXED) + a[i + 1].strip('/'))
        elif k == '--map':
            rel, path = a[i + 1].split('=', 1)
            MAPS[rel.strip('/')] = Path(path)
    if MAPS and root is None:
        root = FIXED                                 # bind even when only maps are given
    mod, call, rebinds = load(step, root)
    if cmd == 'plan':
        for name, old, new in rebinds:
            print(f'{name}: {str(old)[:90]} -> {str(new)[:90]}')
        print('missing inputs under root:', *[p.as_posix() for p in missing(rebinds)] or ['none'], sep='\n  ')
    elif cmd == 'stage':
        print(call(mod, root))


if __name__ == '__main__':
    main()
