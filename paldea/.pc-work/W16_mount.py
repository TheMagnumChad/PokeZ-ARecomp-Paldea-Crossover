"""W16 (overworld behavior): verify and mount the staged wild_single overlay into a private QA data dir.

verify() re-reads D:/.../private/w16/overlay, checks every size/SHA-256 in overlay-manifest.json,
decodes every generated record through Z-A's own wild_single / chara_anime .bfbs, and checks that
each merged catalogue lists every stock stem plus every generated stem, sorted.

mount(data) copies the files into `data` (a fresh private QA data directory; mods/w16-overworld-behavior
must not exist yet) after verify(). It composes with other private mods because it only adds
mods/w16-overworld-behavior. Copies only; no game launch, no lock, no saves.
Usage: W16_mount.py            (verify only)
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from W9_flat import Schema  # noqa: E402
from W16_behavior import (ANIME_CATALOGUE, ANIME_DIR, LOGICAL_ANIME_CATALOGUE, LOGICAL_ANIME_DIR,  # noqa: E402
                          LOGICAL_CATALOGUE, LOGICAL_DIR, MOD, OVERLAY, SOURCE, ZA_CATALOGUE, ZA_DIR)
from W16_flatwalk import Walk  # noqa: E402


def verify():
    manifest = json.loads((OVERLAY / 'overlay-manifest.json').read_text(encoding='utf-8'))
    if manifest.get('sv_identity') != SOURCE.identity():
        raise ValueError('W16 overlay belongs to a different SV source')
    schema = Schema((ZA_DIR / '0001_00_00.bfbs').read_bytes())
    stock = Walk(ZA_CATALOGUE.read_bytes()).root()['f0']
    anime_schema = Schema((ANIME_DIR / '0001_00_00.bfbs').read_bytes())
    stock_anime = Walk(ANIME_CATALOGUE.read_bytes()).root()['f0']
    generated = []
    anime_generated = []
    stems = anime_stems = None
    for row in manifest['files']:
        body = (OVERLAY / row['relative_file']).read_bytes()
        if os.environ.get('SR_FAST_STAGE') == '1':   # SR/SV digest cache (body is still read for decoding below)
            import SR_stage_cache
            bad = not SR_stage_cache.file_ok(OVERLAY / row['relative_file'], row['size'], row['sha256'])
        else:
            bad = len(body) != row['size'] or sha256(body).hexdigest() != row['sha256']
        if bad:
            raise ValueError(f'staged file changed: {row["logical_path"]}')
        if row['logical_path'] == LOGICAL_CATALOGUE:
            stems = Walk(body).root()['f0']
            continue
        if row['logical_path'] == LOGICAL_ANIME_CATALOGUE:
            anime_stems = Walk(body).root()['f0']
            continue
        if row['logical_path'].startswith(LOGICAL_ANIME_DIR):
            stem = row['logical_path'][len(LOGICAL_ANIME_DIR):].removesuffix('.bin')
            if stem in stock_anime or (ANIME_DIR / (stem + '.bin')).exists():
                raise ValueError(f'overlay would replace a stock chara_anime record: {stem}')
            rec = anime_schema.decode(body)['root']
            if len(rec) != 1 or not any(any(rec[0][m]) for m in ('ground', 'water', 'sky')):
                raise ValueError(f'{stem}: chara_anime does not decode with a movement medium')
            anime_generated.append(stem)
            continue
        if not row['logical_path'].startswith(LOGICAL_DIR):
            raise ValueError(f'unexpected path {row["logical_path"]}')
        stem = row['logical_path'][len(LOGICAL_DIR):].removesuffix('.bin')
        if stem in stock or (ZA_DIR / (stem + '.bin')).exists():
            raise ValueError(f'overlay would replace a stock record: {stem}')
        rec = schema.decode(body)['root']
        if len(rec) != 1 or not rec[0].get('aiTags') or rec[0].get('reaction') is None:
            raise ValueError(f'{stem}: record does not decode as one tagged WildSingle')
        generated.append(stem)
    if stems is None or stems != sorted(set(stock) | set(generated)):
        raise ValueError('merged catalogue does not equal stock + generated stems')
    if anime_stems is None or anime_stems != sorted(set(stock_anime) | set(anime_generated)):
        raise ValueError('merged chara_anime catalogue does not equal stock + generated stems')
    return {'mod': MOD, 'generated_records': len(generated), 'catalogue_stems': len(stems),
            'generated_anime_records': len(anime_generated), 'anime_catalogue_stems': len(anime_stems),
            'stock_stems': len(stock), 'files': len(manifest['files'])}


def mount(data):
    data = Path(data)
    target_root = data / 'mods' / MOD
    if not data.is_dir() or target_root.exists():
        raise ValueError('Expected a private QA data directory without mods/' + MOD)
    report = verify()
    manifest = json.loads((OVERLAY / 'overlay-manifest.json').read_text(encoding='utf-8'))
    for row in manifest['files']:
        target = data / row['relative_file']
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(OVERLAY / row['relative_file'], target)
    return manifest['files'], report


if __name__ == '__main__':
    print(json.dumps(verify(), indent=1))
    if len(sys.argv) > 1 and sys.argv[1] == '--dry-mount':
        import tempfile
        with tempfile.TemporaryDirectory(dir=r'D:\Games\Paldea\temp') as tmp:
            rows, _ = mount(tmp)
            print(json.dumps({'dry_mounted_files': len(rows)}))
