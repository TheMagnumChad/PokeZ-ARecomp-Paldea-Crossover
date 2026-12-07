"""TR-W17-5 layer for run_unified_za_qa's LAYERS signature (value, data).

W12 (w12-sv-pokemon -01, hard links) + W17_mount, as za_w17_layer, then the ONE system_flag.bin provider: the
pinned shared W7 table mods/w7-sv-flags (AJ_W7_sv_registration_boot, 1,892 rows, manifest 275f191f...). It has
all eight W17 unlock names, FSYS_RIDE_ENABLE and stock FLAG_DLC_DEX_ENABLE. mods/w17-flag-registration is
retired (W17_flag_registration.py keeps only the name list W7 imports); AJ's mount refuses a second provider.
add_shared_flags(data) is reused by the -02 layer (W17_w12_02.py)."""
import AJ_W7_sv_registration_boot as table


def add_shared_flags(data):
    manifest, payload = table.checked_overlay()
    table.mount(data, manifest, payload)
    return {'mod': table.MOD, 'layer_file': table.LAYER_FILE, 'rows': table.ROW_COUNT,
            'overlay_bytes': manifest['overlay_bytes'], 'manifest_sha256': table.MANIFEST_SHA}


def mount(value, data):
    import za_w17_layer
    result = za_w17_layer.mount(value, data)
    result['system_flags'] = add_shared_flags(data)
    return result
