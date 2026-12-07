"""Use the normal hidden QA runner with a read-only W4 asset mount."""

from pathlib import Path
import sys

import run_unified_za_qa as qa
import za_w4_area_layer


def mount(value, data):
    return za_w4_area_layer.mount(value, data, link_readonly_assets=True)


if __name__ == '__main__':
    qa.LAYERS['w4_area_ingredient'] = 'CI_run_mesagoza'
    raise SystemExit(qa.main(Path(sys.argv[1])))
