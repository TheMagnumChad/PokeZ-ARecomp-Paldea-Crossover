"""VY: shared helper for small world-space parts linked from one always-loaded bk (vy72 method, any bk).
part(stem, objects, bk) -> {romfs path: bytes}: part scene p1_wrld/<stem> (stock label/default/flag as the stock
tower_aura40 scene) + SV's bk<bk> with a SubScene link appended (base = SV's own bk; refuse if a stack layer owns it:
pass base=bytes to build on that layer's bk instead). write(out, files, src, report) writes OUT/romfs + manifest."""
import hashlib, json
from pathlib import Path

import W4_scene_write as W

STOCK_FX = 'world/ik_scene/effect/field/enviroment/tower/tower_aura40_/tower_aura40_0.trscn'


def stock_scene():
    from W4_streaming_tree import resolve, ZA
    from probe_world_resources import _Budget
    return W.parse(bytes(resolve(ZA, [STOCK_FX], _Budget(), limit=64 << 20)[STOCK_FX]))


def part(stem, objects, bk, base=None):
    import VY_stream_variants as SV
    import W4V_layers as L
    st = stock_scene()
    body = W.write({'label': st['label'], 'default': st['default'], 'objects': objects, 'deps': [], 'flag': st['flag']})
    assert len(W.parse(body)['objects']) == len(objects)
    logical, numbered, literal = L.part_names('p1_wrld', stem)
    s = W.parse(base) if base else SV._read(SV.BK.format(b=bk, s='{s}'))
    s['objects'] = [*s['objects'], W.subscene(literal)]; s['deps'] = [*s['deps'], literal]
    out = {logical: body, numbered: body}
    b = W.write(s); assert W.parse(b) == s
    out.update({SV.BK.format(b=bk, s=x): b for x in ('', '_0')})
    return out


def write(out, files, src, report):
    root = Path(out); assert not root.exists(), root
    rows = {}
    for rel, body in files.items():
        d = root / 'romfs' / rel; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(body)
        rows[rel] = {'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)}
    (root / f'{root.name}.json').write_text(json.dumps({'src': src, 'report': report, 'files': rows}, indent=1))
    return root
