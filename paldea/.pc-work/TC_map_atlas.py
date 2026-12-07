"""TC: W21 install step `tc-map-atlas` - the four release map atlases as private install-layer data.

  TC_map_atlas.py build (--reference | --config C) --out DIR   write DIR/host/map/{lumiose,paldea,kitakami,blueberry}.bc1
  TC_map_atlas.py check [--out DIR]                            verify DIR against the host loader's expectations

Host loader contract (za_private_map_atlas_backend.c, QA_MAP_ATLAS_*): the file is read with fread and must be EXACTLY
4096*4096/2 = 8,388,608 bytes (no header, no mip chain, no trailing byte): one single-mip BC1 (DXT1) texture in LINEAR 4x4
block order (the texture upload applies the swizzle itself), and tex_hash_full(bytes) must equal the role hash the host
was built with. So the only "header" is the size plus that hash. A file that fails either is ignored by the host (stock map).

Roles/hashes: Lumiose (role 1) and Paldea (role 2) are the BB/Task B constants (za_map_scene_region.ROLES); Kitakami (3)
and Blueberry (4) are SP's (SP_stage.REGIONS, map-dlc-01/regions.json). Production recipes are the existing ones, run on
the player's own copies (nothing is read from the private fixture stages except the pinned reference):
  lumiose   stock Z-A map_field_01 ARC (za_lumiose_stock_atlas_stage: read_variant_01) -> backend.lumiose_payload
  paldea    Violet 10x10 map tiles (violet_paldea_private_map_atlas.read_tiles) -> encode_mip -> linear_blocks
  kitakami/blueberry  ymap_ter_dlc{1,2}_normal 4x4 BC7 tiles (SP_stage.read_region_tiles/compose) -> same encoder
Reference mode reads the retained fixture images; owned mode patches the same image constants to the player's validated
Z-A and SV RomFS images (sv_source / AY_game_paths). In owned mode a region whose bytes differ from the host hash (another
Scarlet/Pillow build, different SV revision) is skipped and recorded in the manifest (the host would refuse it anyway, and
W21_launch then seals no atlas path for it); reference mode fails hard. Output goes only into the private D: stage.
"""
import json
import os
import sys
from argparse import ArgumentParser
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PRIVATE = Path('D:/Games/Paldea/pc-agent-20261114/private')
REFERENCE_OUT = PRIVATE / 'chatgpt/TC/map-atlas-01'
MAP_DIR = 'host/map'
SIDE = 4096
BYTES = SIDE * SIDE // 2
HOST_SOURCE = HERE / 'za_private_map_atlas_backend.c'
# role -> (pinned linear sha256, role fast hash). Kitakami/Blueberry equal SP map-dlc-01/regions.json.
EXPECTED = {
    'lumiose': (1, '59d3b3d7daaedff51298d8a8d3975b5de9c10ff344d61562a0ecb407513b0cf8', '89994d9d60fa803a'),
    'paldea': (2, '988b28d1aad8cc7ba2132dac0688a1d45d61b59a0ae2e0a597dfb99cb47f93fb', 'e82b59d3f5b7f1fe'),
    'kitakami': (3, '77c4edc65c5037516598fe87a2b6be0b6c626216a83d8d9723d7f56b2377f2ea', 'fe9a4542fc295964'),
    'blueberry': (4, '8ad42f89552c8357bd25c7030231cec2741a696e6ff9a46df7d11d3643b79667', 'd1421705a41becbf'),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def host_constants():
    """(side, bytes) the host loader hard-codes, read from the loader source."""
    import re
    body = HOST_SOURCE.read_text(encoding='utf-8')
    side = int(re.search(r'#define QA_MAP_ATLAS_SIDE (\d+)u', body).group(1))
    require('QA_MAP_ATLAS_SIDE * QA_MAP_ATLAS_SIDE / 2u' in body and 'fgetc(file) == EOF' in body,
            'The host atlas loader no longer reads exactly side*side/2 bytes')
    return side, side * side // 2


def fast_hash(blob):
    import za_private_map_atlas_backend as backend
    return f'{backend.mip.mips.tex_hash_full(memoryview(blob)):016x}'


def validate_atlas(blob, region):
    """Raise unless blob is what the host accepts for this region role."""
    side, size = host_constants()
    require((side, size) == (SIDE, BYTES), 'host loader geometry changed')
    require(len(blob) == size, f'{region}: {len(blob)} bytes, the host loader requires exactly {size}')
    _, sha, fast = EXPECTED[region]
    require(fast_hash(blob) == fast, f'{region}: fast hash differs from the host role hash {fast}')
    require(sha256(blob).hexdigest() == sha, f'{region}: sha256 differs from the pinned atlas')
    return fast


def sources(reference):
    """(za_romfs, sv Source). Reference = the retained fixture images, owned = the validated launcher copies."""
    import sv_source
    if reference:
        return None, sv_source.Source('violet', sv_source.FIXTURE_ROMFS)
    za, _ = sv_source.game_paths()
    image = Path(za.romfs)
    return (image if image.is_file() else image / 'romfs.bin'), sv_source.selected()


def make_lumiose(za_image):
    import za_poco_map_loose_texture_probe as probe
    import za_private_map_atlas_backend as backend
    prior = probe.mips.prior
    with ExitStack() as stack:
        if za_image is not None:
            require(Path(za_image).stat().st_size == prior.IMAGE_SIZE, 'Owned Z-A image is not the admitted 2.0.2 build')
            stack.enter_context(patch.object(prior, 'IMAGE', Path(za_image)))
        with probe.read_variant_01() as (raw, _, _):
            return backend.lumiose_payload(raw)[0]


def make_paldea(sv):
    import violet_paldea_private_map_atlas as atlas
    import za_private_map_atlas_backend as backend
    with ExitStack() as stack:
        if sv.game is not None:
            require(sv.romfs.stat().st_size == atlas.source.ROMFS_SIZE, 'Owned SV image is not the admitted 4.0.0 build')
            stack.enter_context(patch.object(atlas.source, 'IMAGE', sv.romfs))
        with atlas.read_tiles() as image:
            tiled = atlas.encode_mip(image)
    return backend.linear_blocks(tiled, atlas.mip.SIDE, atlas.mip.BLOCK_HEIGHT)


def make_dlc(region, sv):
    import SP_stage as sp
    import violet_paldea_private_map_atlas as atlas
    import za_private_map_atlas_backend as backend
    with patch('sv_source.fixture_or_selected', lambda: sv):
        image = sp.compose(sp.read_region_tiles(sp.REGIONS[region]['dlc']))
    tiled = atlas.encode_mip(image)
    return backend.linear_blocks(tiled, atlas.mip.SIDE, atlas.mip.BLOCK_HEIGHT)


def build(reference, out):
    out = Path(out)
    require(not (out / 'manifest.json').exists(), f'{out} exists: use a fresh stage revision')
    za, sv = sources(reference)
    makers = {'lumiose': lambda: make_lumiose(za), 'paldea': lambda: make_paldea(sv),
              'kitakami': lambda: make_dlc('kitakami', sv), 'blueberry': lambda: make_dlc('blueberry', sv)}
    regions = {}
    for region, make in makers.items():
        role, sha, fast = EXPECTED[region]
        row = {'role': role, 'host_fast_hash': fast, 'pinned_sha256': sha}
        try:
            blob = make()
            validate_atlas(blob, region)
        except Exception as error:   # owned copies may differ (see docstring); reference must not
            if reference:
                raise
            row.update(status='skipped', reason=f'{type(error).__name__}: {str(error)[:200]}')
        else:
            target = out / MAP_DIR / f'{region}.bc1'
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as stream:
                stream.write(blob)
            row.update(status='written', file=f'{MAP_DIR}/{region}.bc1', bytes=len(blob), sha256=sha256(blob).hexdigest())
        regions[region] = row
        print(f'TC {region}: {row["status"]}', flush=True)
    manifest = {'kind': 'tc_map_atlases', 'source': 'reference' if reference else 'owned', 'side': SIDE, 'bytes': BYTES,
                'format': 'single-mip BC1_RGBA_UNORM linear 4x4 blocks, no header (host fread exact size + role hash)',
                'regions': regions}
    (out / 'manifest.json').parent.mkdir(parents=True, exist_ok=True)
    with (out / 'manifest.json').open('x', encoding='utf-8') as stream:
        json.dump(manifest, stream, indent=1, sort_keys=True)
    return manifest


def check(out):
    out = Path(out)
    manifest = json.loads((out / 'manifest.json').read_bytes())
    require(manifest['kind'] == 'tc_map_atlases' and (manifest['side'], manifest['bytes']) == (SIDE, BYTES), 'bad manifest')
    written = 0
    for region, row in manifest['regions'].items():
        require(row['role'] == EXPECTED[region][0], f'{region}: role changed')
        if row['status'] == 'skipped':
            require(not (out / MAP_DIR / f'{region}.bc1').exists(), f'{region}: skipped but a file exists')
            continue
        blob = (out / row['file']).read_bytes()
        validate_atlas(blob, region)
        require(sha256(blob).hexdigest() == row['sha256'], f'{region}: manifest digest differs')
        written += 1
    require(manifest['source'] == 'owned' or written == len(EXPECTED), 'reference stage must carry all four atlases')
    return written


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=('build', 'check'))
    cli.add_argument('--reference', action='store_true')
    cli.add_argument('--config')
    cli.add_argument('--out', default=str(REFERENCE_OUT))
    args = cli.parse_args()
    if args.mode == 'build':
        require(bool(args.reference) != bool(args.config or os.environ.get('AY_CONFIG')),
                'Choose --reference or an owned --config (AY_CONFIG)')
        if args.config:
            os.environ['AY_CONFIG'] = args.config
        build(args.reference, args.out)
    else:
        print(f'TC map atlas stage ok: {check(args.out)} atlases')
