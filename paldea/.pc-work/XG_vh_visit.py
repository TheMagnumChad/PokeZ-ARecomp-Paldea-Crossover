"""Runtime-only VH adapter for a pinned stock-position-trigger layer."""
from hashlib import sha256
import json
from pathlib import Path

from XG_visit_merge import MAP, REG, merge


def vh_merge(manifest, overlay_romfs, data):
    manifest = Path(manifest)
    pin = json.loads(manifest.read_bytes())
    if pin['kind'] != 'xg_visit_contacts' or pin['member'] != 'contact.json':
        raise ValueError('Unexpected Fly visit manifest')
    raw = manifest.with_name('contact.json').read_bytes()
    if sha256(raw).hexdigest() != pin['sha256']:
        raise ValueError('Fly visit layer digest mismatch')
    layer = json.loads(raw)
    if not layer['boxes'] or layer['mounted']:
        raise ValueError('Expected an unmounted contact layer')
    ov = Path(overlay_romfs)
    mods = sorted(p for p in (Path(data)/'mods').glob('*/romfs') if p.parent != ov.parent)
    effective = {}
    for rel in (MAP, REG):
        for root in (ov, *mods):
            member = root/rel
            if member.is_file():
                effective[rel] = member.read_bytes()
                break
    if len(effective) != 2:
        from W9_archive import Game
        with Game('za') as stock:
            for rel in (MAP, REG):
                if rel not in effective:
                    effective[rel] = stock.read_required(rel)
    outputs = merge(effective.__getitem__, layer)
    for rel, body in outputs.items():
        dest = ov/rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.unlink(missing_ok=True)
        with dest.open('xb') as out:
            out.write(body)
    return {'manifest': str(manifest), 'sha256': pin['sha256'],
            'scene_contacts': len(layer['boxes']),
            'merged': {rel: sha256(body).hexdigest() for rel, body in outputs.items()}}
