"""Stage the SV textures needed by the legacy W12 layer in W18 runs."""

TEXTURE_MOD = 'w18-w12-textures-01'


def stage(source):
    from FO_refcheck import manifest_rows
    from FP_w12 import missing_textures, recover
    from W12_mount import MODS, seal

    target = MODS / TEXTURE_MOD
    manifest = target / 'overlay-manifest.json'
    if manifest.is_file():
        remaining = missing_textures(source, dict(manifest_rows(manifest, TEXTURE_MOD)))
        if remaining:
            raise ValueError(f'W18 needs a new texture stage for {len(remaining)} missing textures')
        return

    (target / 'romfs').mkdir(parents=True, exist_ok=True)
    recover(source, target / 'romfs')
    seal(TEXTURE_MOD)
