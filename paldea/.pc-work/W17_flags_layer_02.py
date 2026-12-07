"""TR-W17-5 layer on W12 -02: W17_w12_02.mount (w12-sv-pokemon-02 as w12-sv-pokemon, then W17_mount), then the
shared W7 table mods/w7-sv-flags as the only system_flag.bin provider (za_w17_flags_layer.add_shared_flags)."""
import W17_w12_02
import za_w17_flags_layer


def mount(value, data):
    result = W17_w12_02.mount(value, data)
    result['system_flags'] = za_w17_flags_layer.add_shared_flags(data)
    return result
