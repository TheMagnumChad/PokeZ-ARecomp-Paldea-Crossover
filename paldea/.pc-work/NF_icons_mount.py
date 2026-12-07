"""Mount W18 with real SV menu icons and retain W18's six custom portraits."""

import AR_apply_icons
import run_w18_custom_lead_qa as w18

LAYER = 'w18_custom_ingredient_ar'


def mount(value, data):
    from AS_run_w18_mega import apply_pins

    apply_pins()
    state = w18.mount(value, data)
    state['ar_icons'] = AR_apply_icons.apply(data, include_custom=False)
    return state
