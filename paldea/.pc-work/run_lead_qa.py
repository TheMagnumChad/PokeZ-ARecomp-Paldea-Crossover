"""Lead-thread runner: run_unified_za_qa with extra LAYERS entries for W16, W9 and W17 overlays (shared runner untouched)."""
import sys

import run_unified_za_qa as qa

qa.LAYERS['w16_behavior_ingredient'] = 'za_w16_layer'
qa.LAYERS['w9_boss_ingredient'] = 'za_w9_layer'
qa.LAYERS['w17_pokedex_ingredient'] = 'za_w17_layer'

if __name__ == '__main__':
    raise SystemExit(qa.main(sys.argv[1]))
