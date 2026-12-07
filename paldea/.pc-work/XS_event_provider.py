"""XS event provider (VX_event_contract.md): the four Starfall base barrage menus (Schedar, Navi, Ruchbah, Caph) as ONE
provider delta on the opening's event_ik.blua, instead of UT.mount writing a whole event_ik.blua into the base layer.

No XS stage ships event_ik.blua (xs-bases-01/02, xs-cass-01, xs-finale-02, xs-epilogue-01, xs-starfall-flags-01: 0
files). The only writer is UT.mount (via XS_bases2 mount / XS_bases_rel), which prepends a W25C dispatcher block per base.
Keys stay UT's generated form W25C_ut_<base> (UT menu_rows; unique per base, distinct from UT Segin's W25C_ut_segin).

    python -B XS_event_provider.py build [--root <private>]   -> <private>/xs-event-provider-01/event-provider/
    python -B XS_event_provider.py check [--root <private> | --provider <layer dir>]   -> VX compose vs the opening
mount(packaged, root, **kw): UT.mount for a base whose menus are already in the served (composed) event_ik: verifies
the keys are there and removes UT's event_ik copy from the mounted mod (contract rule 1).
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OPENING = Path('D:/Games/Paldea/shared-build/store/ek5@c87b927395/romfs/script/lua/bin/release/event_ik/event_ik.blua')
OPENING_SHA = 'fe65335b1d7f'
BASES = ('schedar', 'navi', 'ruchbah', 'caph')
NAME = 'xs-event-provider-01'
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
STAGES, OUT = PRIVATE / 'xs-bases-02', PRIVATE / NAME     # XS_owned rebinds these per copy


def private(argv):
    return Path(argv[argv.index('--root') + 1]) if '--root' in argv else Path('D:/Games/Paldea/pc-agent-20261114/private')


def menus(stages):
    import XS_bases2 as X2
    out = {}
    for base in BASES:
        X2.use(base)
        rec = json.loads(X2.UT.long(stages / f'{base}-01' / 'manifest.json').read_bytes())
        out.update(X2.UT.menu_rows(rec['ut'], rec['entries'])[0])
    return out


def build(root=None):
    import W25C_menu as menu
    raw = OPENING.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if not sha.startswith(OPENING_SHA):
        raise ValueError(f'opening event_ik changed: {sha}')
    stages, home = (root / 'xs-bases-02', root / NAME) if root else (STAGES, OUT)
    m = menus(stages)
    body = menu.patch(raw, m, extend=True)
    menu.check(body, m)
    out = home / 'event-provider'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'event_ik.blua').write_bytes(body)
    (out / 'provider.json').write_text(json.dumps(dict(
        provider=NAME, base='opening', base_sha256=sha, keys=sorted(m), owner='XS',
        note='Starfall bases 2-5 barrage menus (UT menu_rows per base), prepended W25C dispatcher blocks'), indent=1))
    return out, sorted(m)


def check(root, layer=None):
    out = (layer or root / NAME) / 'event-provider'
    test = Path('D:/Games/Paldea/temp/xs/event_ik.test.blua')
    r = subprocess.run([sys.executable, '-B', str(HERE / 'VX_event_compose.py'), 'compose', str(test), str(OPENING),
                        f'XS={out / "event_ik.blua"}@{OPENING}'], capture_output=True, text=True, cwd=HERE)
    print(r.stdout.strip() or r.stderr.strip()[-400:])
    return r.returncode


def served_keys(raw):
    """Dispatch keys of a composed (VX graft) script: every grafted child's keys plus the base dispatcher's."""
    import VX_event_compose as VX
    tail, k, kids, _ = VX.behaviour(raw)
    raw_keys = set().union(*(c[2] for c in kids)) | VX.keys(list(tail), list(k))
    return {v[1].decode() if isinstance(v, tuple) and isinstance(v[1], bytes) else v for v in raw_keys}  # (type, bytes)


def mount(packaged, root, **kw):
    """UT.mount on a build whose event_ik is VX-composed: W25C_menu.check reads only the inline (non-graft) layout,
    so patch/check are replaced by a key check on the served script, and UT's copy is dropped from the mounted mod."""
    import W25C_menu as menu
    import XS_bases2 as X2
    UT = X2.UT
    patch, check_ = menu.patch, menu.check

    def present(raw, m, **_):
        missing = set(m) - served_keys(raw)
        if missing:
            raise ValueError(f'XS menus not in the served event_ik (recompose with xs-event-provider): {sorted(missing)}')
        return raw
    menu.patch, menu.check = present, present
    try:
        report = UT.mount(packaged, root, **kw)
    finally:
        menu.patch, menu.check = patch, check_
    for f in Path(packaged, 'mods').glob('*/romfs/' + menu.EVENT):
        if f.relative_to(Path(packaged, 'mods')).parts[0] in ('w5-wrlv', 'ut'):
            f.unlink()
    return report


if __name__ == '__main__':
    cmd, root = sys.argv[1], private(sys.argv)
    if cmd == 'build':
        print(*build(root))
    elif cmd == 'check':                     # --provider DIR: the layer folder itself (W21: {private}/{ws}xs-event-provider-01)
        a = sys.argv
        raise SystemExit(check(root, Path(a[a.index('--provider') + 1]) if '--provider' in a else None))
