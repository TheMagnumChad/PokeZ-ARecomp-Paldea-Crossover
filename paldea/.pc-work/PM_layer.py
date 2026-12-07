"""PM layer (run_unified_za_qa / W24_sv_layer base layer): OZ_layer's mount for the oz-ap2-tf22 stage, then append the
stage's `root_links` (Penny's city container + court container) to the mounted Mesagoza city root, when that root is in the
tree (CE/DY city stack mounted under it). Without the city root Penny is not reachable from a p1_wrld-only mount; the
result reports it (`city_root`) instead of failing, so Arven still works.

value = {'oz': 'oz-ap2-tf22', 'w6t': {<W6T ingredient>}}   (same as OZ_layer)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import OZ_layer as base  # noqa: E402


def _patch_city_root(data, m):
    """Append the links to every mounted copy of the city root (plain and _0 spelling). Mounted copies may be hard links
    into a CE/DY stage, so each file is replaced by a private one (never written through the link)."""
    import os
    import W4_scene_write as W
    out = {}
    root = m['city_root']
    names = (root, root.replace('.trscn', '_0.trscn'))
    for area, links in m['root_links'].items():
        found = [p for n in names for p in Path(data).glob('mods/*/romfs/' + n)]
        if not found:
            out[area] = 'absent'
            continue
        done = []
        for path in found:
            long = Path('\\\\?\\' + str(path.resolve()))
            s = W.parse(long.read_bytes())
            todo = [l for l in links if l not in s['deps']]
            if len(todo) not in (0, len(links)):
                raise ValueError(f'city root partly linked: {path}')
            for l in todo:
                s['objects'].append(W.subscene(l))
                s['deps'].append(l)
            if todo:
                body = W.write(s)
                if W.parse(body) != s:
                    raise ValueError('city root did not read back')
                os.remove(long)
                long.write_bytes(body)
            done.append(path.parent.parent.parent.name + '/' + path.name)
        out[area] = done
    return out


def mount(value, data):
    res = base.mount(value, data)
    m = base.verify(value['oz'])
    res['city_root'] = _patch_city_root(data, m) if m.get('root_links') else None
    return res


def dry_check(value):
    res = base.dry_check(value)
    m = base.verify(value['oz'])
    return dict(res, root_links=m.get('root_links'))
