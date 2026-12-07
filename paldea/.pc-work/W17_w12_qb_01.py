"""W17 on W12 -02, then the QB-only texture repair, then W17's Pokédex overlay."""
import W12_qb_texture_layer
import W17_mount
import W17_w12_02


def mount(value, data):
    w12 = W17_w12_02.mount_w12(data)
    textures = W12_qb_texture_layer.mount(data)
    dex = W17_mount.mount(data, value)
    return {'mode': 'w17', 'value': value, 'w12': w12, 'w12_qb_textures': textures, 'w17': dex}
