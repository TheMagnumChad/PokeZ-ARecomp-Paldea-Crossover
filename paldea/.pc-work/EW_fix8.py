"""Static Fix 8 coverage for composite trainer stages."""
import hashlib
import json
from functools import lru_cache
from pathlib import Path

PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
STAGE = PRIVATE / 'chatgpt/EW-tf8'
ORDER = ['W12', 'W16', 'trainer']


@lru_cache(maxsize=1)
def sources():
    import W6C_build as b
    from W16_flatwalk import Walk
    from W16_behavior import ZA_CATALOGUE, ANIME_CATALOGUE, OVERLAY, LOGICAL_DIR, LOGICAL_ANIME_DIR
    schema = b.Schema(b._za(b.TRDATA_BFBS))
    stock = set(Walk(ZA_CATALOGUE.read_bytes()).root()['f0'])
    paths = {r['logical_path'] for r in json.loads((OVERLAY/'overlay-manifest.json').read_bytes())['files']}
    anime = set(Walk(ANIME_CATALOGUE.read_bytes()).root()['f0'])
    wild_added = {p[len(LOGICAL_DIR):-4] for p in paths if p.startswith(LOGICAL_DIR)}
    anime_added = {p[len(LOGICAL_ANIME_DIR):-4] for p in paths if p.startswith(LOGICAL_ANIME_DIR)}
    overlay = (stock | wild_added) & (anime | anime_added)
    stock &= anime
    original = schema.decode(b._za(b.L['trdata']), enum_names=False)['values']
    return schema, stock, overlay, {r['trid']: r for r in original}


def check_party(body):
    schema, stock, overlay, original = sources()
    missing = set()
    for row in schema.decode(body, enum_names=False)['values']:
        if row == original.get(row['trid']):
            continue
        for i in range(1, 7):
            poke = row[f'poke{i}']
            stem = f"{poke['devId']:04}_{poke['formId']:02}_00"
            if poke['devId'] and stem not in stock and stem not in overlay:
                missing.add((row['trid'], stem))
    if missing:
        raise ValueError(f'Fix 8 missing party records: {sorted(missing)}')


def verify(value):
    import W16_mount
    stage = PRIVATE/'chatgpt/EZ' if value.get('ez_revision') else STAGE
    manifest = (stage / (value['w6t'] + '.json')).read_bytes()
    if hashlib.sha256(manifest).hexdigest() != value['fix8']:
        raise ValueError('Fix 8 stage pin changed')
    for path, digest in json.loads(manifest)['fix8']['tables'].items():
        if hashlib.sha256((PRIVATE/path).read_bytes()).hexdigest() != digest:
            raise ValueError(f'Fix 8 TrainerData changed: {path}')
    if value.get('ez_revision'):
        import EZ_w16
        path = W16_mount.OVERLAY/'overlay-manifest.json'
        if (path.parent.resolve() != EZ_w16.REV.resolve()
                or hashlib.sha256(path.read_bytes()).hexdigest() != json.loads(manifest)['ez_revision']):
            raise ValueError('EZ W16 overlay pin changed')
        EZ_w16.check(path.parent, ())
    else:
        W16_mount.verify()
    return ORDER


def mount(value, data):
    import W16_mount
    verify(value)
    if value.get('ez_revision'):
        import EZ_w16
        EZ_w16.mount(Path(data))
    else:
        W16_mount.mount(Path(data))
