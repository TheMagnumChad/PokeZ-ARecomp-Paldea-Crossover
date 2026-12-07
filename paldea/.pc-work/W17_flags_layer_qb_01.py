"""W17 flags layer on W12 -02 followed by the QB-only texture repair."""
import W17_w12_qb_01
import za_w17_flags_layer


def mount(value, data):
    result = W17_w12_qb_01.mount(value, data)
    result['system_flags'] = za_w17_flags_layer.add_shared_flags(data)
    return result
