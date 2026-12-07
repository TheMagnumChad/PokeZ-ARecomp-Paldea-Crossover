"""XD: the one event_ik edit the Klawf chain needs (UW's Herba feeding menus, W25C block on proto 6340), composed onto
the candidate group's event_ik instead of UW's whole stock-based copy (VX R11 owner note for un-titans-06).

Why it is needed: Arven's picnic talk ends in `W25C` menu calls; accepting runs UW's result rows (kind 10), which
write FSYS_RIDE_DASH_ENABLE. Without the block the menu never opens and dash is never written (b02/c02 fail).

  XD_event.py dry     rebuild UW's menus; prove patch(stock, menus) == uw-herba's shipped event_ik byte for byte;
                      compose on the candidate group's event_ik (cand-current.json) and run W25C check. Writes nothing.
  XD_event.py stage   same, then write private/xd/event-compose-01/romfs/<EVENT> + manifest.json (refuses existing).
Static only.
"""
import json
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
OUT = PRIVATE / 'xd/event-compose-01'
CAND = Path('D:/Games/Paldea/shared-build/cand-current.json')


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def uw_menus():
    import UW_titans as uw
    from UW_recovery import DEMO_ID
    root = uw.stage_path(uw.PRIVATE, 'stock')
    routes = json.loads((root / 'routes.json').read_bytes())
    keys = {}

    def message(scene, name):
        key = f'msg_{uw.BANK}_{name}'
        require(keys.setdefault(key, (scene, name)) == (scene, name), f'message collision {key}')
        return key
    return uw.script_rows(routes, message, DEMO_ID)[2], root


def build():
    import W25C_menu as menu
    menus, root = uw_menus()
    shipped = (root / 'mods/uw-herba/romfs' / menu.EVENT).read_bytes()
    require(menu.patch(menu.read_stock(), menus) == shipped, 'UW menus do not rebuild the shipped event_ik')
    group = Path(json.loads(CAND.read_text(encoding='utf-8'))['mods']['candidates'])
    base = (group / 'romfs' / menu.EVENT).read_bytes()
    composed = menu.patch(base, menus, extend=True)    # refuses if the base already carries one of these keys
    menu.check(composed, menus)
    return composed, {'event': menu.EVENT, 'base_group': group.name, 'base_sha256': sha256(base).hexdigest(),
                      'uw_shipped_sha256': sha256(shipped).hexdigest(), 'menus': sorted(menus),
                      'sha256': sha256(composed).hexdigest(), 'size': len(composed),
                      'replaces': {'un-titans-06': f'uw-herba/romfs/{menu.EVENT}'}}


if __name__ == '__main__':
    body, man = build()
    if sys.argv[1:] == ['stage']:
        require(not OUT.exists(), f'{OUT} exists')
        t = OUT / 'romfs' / man['event']
        t.parent.mkdir(parents=True)
        t.write_bytes(body)
        (OUT / 'manifest.json').write_text(json.dumps(man, indent=1), encoding='utf-8')
    print(json.dumps({k: man[k] for k in ('base_group', 'sha256', 'size')} | {'menus': len(man['menus'])}))
