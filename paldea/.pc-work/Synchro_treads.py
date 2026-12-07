"""Restore Iron Treads' Violet light panel with a stock Z-A shader variant."""

import json

from build_za_hotel_host_clock import PRIVATE, digest, require


MODEL = 'pm1090_00_00'
DIRECTORY = f'ik_pokemon/data/pm1090/{MODEL}'
GLOW_LAYER = PRIVATE / 'xr-mat-glow-04'
PORTRAIT = PRIVATE / 'synchro-iron-treads-portrait-01/pm1090_00_00_00_0.bntx'
PORTRAIT_SHA = '4b556bf608286375baaa756e5e2a5773f8d3b7237b3d2209b73d6009b4194861'


def normal_portrait():
    """Read the supplied render after the project's portrait encoder imports it."""
    require(digest(PORTRAIT) == PORTRAIT_SHA, 'The approved Iron Treads portrait changed')
    return PORTRAIT.read_bytes()


def mount(data, model_romfs):
    import XR_mat_classes as materials
    from XR_mat_glow import SHARE, from_template

    toolkit = materials.R1.TK
    stock = materials.stock('pm0485_51_00', 'magma')
    original_dir = materials.SV / 'pm1090' / MODEL
    port_dir = model_romfs / DIRECTORY
    destination = data / 'mods/paldea-synchro-iron-treads/romfs'
    mask = 'ik_pokemon/' + SHARE
    source = GLOW_LAYER / 'romfs' / mask
    index = json.loads((GLOW_LAYER / 'xr-mat-glow-04.json').read_bytes())['files'][mask]
    require(digest(source) == index['sha256'], 'The shared Violet glow mask changed')
    target = destination / mask
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('xb') as stream:
        stream.write(source.read_bytes())

    for suffix in ('', '_rare'):
        filename = f'{MODEL}{suffix}.trmtr'
        original = next(m for m in materials.mats(original_dir / filename)['Materials'] if m['Name'] == 'body_c')
        require(original['Shader'][0]['Name'] == stock['Shader'][0]['Name'] == 'InsideEmissionParallax' and
                materials.sw(original) | {'EnableEmissionColorMap': 'False', 'NumMaterialLayer': '5'} ==
                materials.sw(stock), 'Iron Treads no longer matches the stock parallax shader')
        textures = {item['Name']: item['File'] for item in original['Textures']}
        emission = textures.pop('EmissionColorMap')
        texture = materials.R1.zf.Bntx((original_dir / emission).read_bytes()).textures[0]
        rgba = texture.decode(0, 0).convert('RGBA')
        channels = rgba.getextrema()
        require(all(low == high for low, high in channels), 'Expected the uniform Violet glow color')
        # The stock variant takes its emission color as a linear constant.
        encoded = [low / 255 for low, _ in channels[:3]]
        linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in encoded]
        textures['BaseColorMap'] = emission
        textures['LayerMaskMap'] = f'{MODEL}_black_msk.bntx'
        require(all(name.startswith('../') or (port_dir / name).is_file() for name in textures.values()),
                'An Iron Treads parallax texture is missing from the port')
        glow = from_template(stock, original, textures)
        glow['Name'] = original['Name']
        for param in glow['FloatParams']:
            if param['Name'].startswith('EmissionIntensityLayer'):
                materials.put(param, 0)
        next(param for param in glow['Vec4fParams'] if param['Name'] == 'EmissionColor')['Value'] = dict(
            zip('XYZW', (*linear, 1.0), strict=True))
        port = materials.mats(port_dir / filename)
        slot = next(i for i, mat in enumerate(port['Materials']) if mat['Name'] == glow['Name'])
        port['Materials'][slot] = glow
        output = destination / DIRECTORY / filename
        output.parent.mkdir(parents=True, exist_ok=True)
        toolkit.from_json(json.dumps(port), toolkit.schema_for(str(port_dir / filename)), str(output))
        readback = materials.mats(output)
        require(materials.sw(readback['Materials'][slot]) == materials.sw(stock) and
                readback['Materials'][slot]['Name'] == glow['Name'], 'Iron Treads glow failed material readback')
